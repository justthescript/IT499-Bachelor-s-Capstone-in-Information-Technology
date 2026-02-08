import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from app.core.constants import ALLOWED_PAWLYTICS_STATUSES
import logging

logger = logging.getLogger(__name__)


class PawlyticsClient:
    """
    Pawlytics GraphQL client that authenticates via Auth0 OAuth token endpoint
    using Resource Owner Password Grant, matching the GAS implementation.

    Flow:
      1) POST https://{domain}/oauth/token with:
         client_id, audience, username, password, grant_type=password, scope
      2) Use returned access_token as:
         Authorization: Bearer <token>
      3) Call GraphQL endpoint (PAWLYTICS_API_URL)
    """

    def __init__(self):
        self.base_url = settings.PAWLYTICS_API_URL.rstrip("/")
        self.organization_id = settings.PAWLYTICS_ORGANIZATION_ID

        self.auth0_domain = getattr(settings, "PAWLYTICS_AUTH0_DOMAIN", "pawlytics.auth0.com")
        self.client_id = getattr(settings, "PAWLYTICS_CLIENT_ID", None)
        self.audience = getattr(settings, "PAWLYTICS_AUDIENCE", "https://api.pawlytics.com")

        self.username = settings.PAWLYTICS_USERNAME
        self.password = settings.PAWLYTICS_PASSWORD

        self.timeout = httpx.Timeout(60.0, connect=10.0)

        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    def _get_application_types(self) -> List[str]:
        types_str = settings.PAWLYTICS_APPLICATION_TYPES
        return [t.strip().upper() for t in types_str.split(",") if t.strip()]

    def _ensure_configured(self) -> None:
        missing = []
        if not self.base_url:
            missing.append("PAWLYTICS_API_URL")
        if not self.organization_id:
            missing.append("PAWLYTICS_ORGANIZATION_ID")
        if not self.client_id:
            missing.append("PAWLYTICS_CLIENT_ID")
        if not self.username:
            missing.append("PAWLYTICS_USERNAME")
        if not self.password:
            missing.append("PAWLYTICS_PASSWORD")

        if missing:
            raise RuntimeError(f"Missing required Pawlytics settings: {', '.join(missing)}")

    @staticmethod
    def _safe_preview(value: Any, limit: int = 2000) -> str:
        try:
            text = str(value)
        except Exception:
            return "<unprintable>"
        return text if len(text) <= limit else (text[:limit] + "...[truncated]")

    @staticmethod
    def _extract_graphql_error(data: Any) -> Optional[str]:
        if not isinstance(data, dict):
            return None
        errors = data.get("errors")
        if not isinstance(errors, list) or not errors:
            return None
        first = errors[0]
        if isinstance(first, dict) and first.get("message"):
            return str(first["message"])
        return str(first)

    async def _ensure_authenticated(self) -> None:
        self._ensure_configured()
        if self._access_token is None or (
            self._token_expires_at and datetime.utcnow() >= self._token_expires_at
        ):
            await self._fetch_auth0_token()

    async def _fetch_auth0_token(self) -> None:
        """
        Mirrors GAS getAuthToken():
          POST https://{auth0_domain}/oauth/token
        """
        url = f"https://{self.auth0_domain}/oauth/token"
        payload = {
            "client_id": self.client_id,
            "audience": self.audience,
            "username": self.username,
            "password": self.password,
            "grant_type": "password",
            "scope": "openid profile email",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                url,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "RescueSync/1.0",
                },
            )

        parsed: Optional[Dict[str, Any]] = None
        try:
            maybe = response.json()
            if isinstance(maybe, dict):
                parsed = maybe
        except Exception:
            parsed = None

        if response.status_code != 200:
            body_for_msg = parsed if parsed is not None else self._safe_preview(response.text)
            msg = f"Pawlytics Auth0 token fetch failed HTTP {response.status_code}. Body: {self._safe_preview(body_for_msg)}"
            logger.error(msg)
            raise RuntimeError(msg)

        if not parsed:
            msg = f"Pawlytics Auth0 token fetch returned non-JSON body: {self._safe_preview(response.text)}"
            logger.error(msg)
            raise RuntimeError(msg)

        token = parsed.get("access_token")
        if not token:
            msg = f"Pawlytics Auth0 token response missing access_token. Body: {self._safe_preview(parsed)}"
            logger.error(msg)
            raise RuntimeError(msg)

        expires_in = parsed.get("expires_in", 3600)
        try:
            expires_in_int = int(expires_in)
        except Exception:
            expires_in_int = 3600

        self._access_token = token
        self._token_expires_at = datetime.utcnow() + timedelta(seconds=max(expires_in_int - 60, 0))
        logger.info("Successfully authenticated with Pawlytics via Auth0")

    def _get_headers(self) -> Dict[str, str]:
        if not self._access_token:
            raise RuntimeError("Not authenticated with Pawlytics (missing access token)")
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
            "User-Agent": "RescueSync/1.0",
        }

    async def _execute_graphql(self, query: str) -> Dict[str, Any]:
        await self._ensure_authenticated()

        payload = {"query": query}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(self.base_url, json=payload, headers=self._get_headers())

        parsed: Optional[Dict[str, Any]] = None
        try:
            maybe = response.json()
            if isinstance(maybe, dict):
                parsed = maybe
        except Exception:
            parsed = None

        if response.status_code >= 400:
            body_for_msg = parsed if parsed is not None else self._safe_preview(response.text)
            msg = f"Pawlytics GraphQL HTTP {response.status_code}. Body: {self._safe_preview(body_for_msg)}"
            logger.error(msg)
            raise RuntimeError(msg)

        if parsed is None:
            msg = f"Pawlytics GraphQL returned non-JSON body: {self._safe_preview(response.text)}"
            logger.error(msg)
            raise RuntimeError(msg)

        gql_err = self._extract_graphql_error(parsed)
        if gql_err:
            msg = f"Pawlytics GraphQL error: {gql_err}"
            logger.error("%s full=%s", msg, self._safe_preview(parsed))
            raise RuntimeError(msg)

        return parsed.get("data", {}) or {}

    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    async def get_applications(
        self,
        application_type: str,
        since: Optional[datetime] = None,
        fetch_all: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Fetch applications from Pawlytics matching GAS implementation.

        Args:
            application_type: Application type (FOSTER, ADOPTION)
            since: Only fetch applications created after this datetime (optional)
            fetch_all: If True, return all applications; if False, filter by since date

        Returns:
            List of application dictionaries
        """
        app_type = str(application_type).strip().upper()

        # Build query exactly like GAS - no variables, inline values
        query = f"""
        query {{
          organization_pet_applications(application_type: {app_type}, organization_id: "{self.organization_id}") {{
            entities {{
              airtable_id
              created_at
              applicant_name
              applicant_email
              applicant_phone
              applicant_city
              applicant_state
              applicant_postal_code
              applying_for {{
                name
              }}
              status
              custom_questions {{
                order
                question
                answer_json
              }}
            }}
          }}
        }}
        """

        data = await self._execute_graphql(query)
        wrapper = data.get("organization_pet_applications") or {}
        entities = wrapper.get("entities") or []

        if not isinstance(entities, list):
            logger.warning("Unexpected entities shape for %s: %s", app_type, self._safe_preview(entities))
            return []

        apps: List[Dict[str, Any]] = []
        for ent in entities:
            if isinstance(ent, dict):
                apps.append(self._flatten_application(ent, app_type))

        # For testing: return everything
        if fetch_all:
            return apps

        # Normal behavior: filter by since
        if since:
            if since.tzinfo is None:
                since = since.replace(tzinfo=timezone.utc)

            filtered: List[Dict[str, Any]] = []
            for app in apps:
                created_dt = self._parse_date(app.get("created_at"))
                if created_dt and created_dt >= since:
                    filtered.append(app)
            apps = filtered

        return apps

    def _flatten_application(self, ent: Dict[str, Any], app_type: str) -> Dict[str, Any]:
        """Flatten application entity to match expected format."""
        applying_for = ent.get("applying_for") or ent.get("applyingFor") or {}
        if not isinstance(applying_for, dict):
            applying_for = {}

        # Extract custom questions
        custom_questions = ent.get("custom_questions") or []
        if not isinstance(custom_questions, list):
            custom_questions = []

        return {
            "id": ent.get("airtable_id"),
            "type": app_type,
            "status": ent.get("status"),
            "created_at": ent.get("created_at"),
            "applicant_name": ent.get("applicant_name"),
            "applicant_email": ent.get("applicant_email"),
            "applicant_phone": ent.get("applicant_phone"),
            "applicant_city": ent.get("applicant_city"),
            "applicant_state": ent.get("applicant_state"),
            "applicant_postal_code": ent.get("applicant_postal_code"),
            "pet_name": applying_for.get("name") if applying_for else None,
            "custom_questions": custom_questions,
            "raw": ent,
        }

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO date string to timezone-aware datetime."""
        if not date_str:
            return None
        try:
            dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
            # Ensure timezone-aware
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except Exception:
            return None

    async def get_all_applications_by_types(self, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Fetch all applications for configured types.

        Args:
            since: Only fetch applications created after this datetime (optional)

        Returns:
            List of all application dictionaries across all configured types
        """
        application_types = self._get_application_types()
        logger.info("Configured application types to sync: %s", application_types)

        if not application_types:
            logger.warning("No application types configured (PAWLYTICS_APPLICATION_TYPES is empty)")
            return []

        all_apps: List[Dict[str, Any]] = []

        for app_type in application_types:
            try:
                logger.info("Fetching %s applications from Pawlytics (since=%s)", app_type, since)
                apps = await self.get_applications(application_type=app_type, since=since, fetch_all=(since is None))
                logger.info("Fetched %s %s applications from Pawlytics", len(apps), app_type)
                all_apps.extend(apps)
            except Exception as e:
                logger.error("Error fetching %s applications: %s", app_type, e, exc_info=True)

        logger.info("Total applications fetched: %s", len(all_apps))
        return all_apps

    async def get_pets(
        self,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Fetch ALL pets from Pawlytics with pagination support.

        Args:
            since: Only fetch pets created/updated after this datetime (optional)
            limit: Maximum number of pets to fetch per page

        Returns:
            List of pet dictionaries with comprehensive data
        """
        all_pets = []
        cursor: Optional[str] = None
        page = 1

        while True:
            # Build pagination params
            pagination_params = f'limit: {limit}'
            if cursor:
                pagination_params += f', cursor: "{cursor}"'

            # Build query with pagination cursor support
            query = f"""
            query {{
              publicOrganizationPets(
                organization_id: "{self.organization_id}",
                pagination: {{ {pagination_params} }}
              ) {{
                entities {{
                  id
                  internal_id
                  status
                  adoption_fee {{
                    amount
                    currency
                  }}
                  pet {{
                    id
                    name
                    species
                    breed_dog
                    breed_cat
                    breed_small_animal
                    color
                    description
                    special_needs
                    gender
                    weight_lbs
                    altered
                    mixed
                    weight {{
                      unit
                      value
                    }}
                    estimated_birth_date
                    good_with_cats
                    good_with_dogs
                    good_with_children
                    housetrained
                    needs_experienced_adopter
                    images {{
                      url
                    }}
                  }}
                }}
                cursor
              }}
            }}
            """

            data = await self._execute_graphql(query)
            wrapper = data.get("publicOrganizationPets") or {}
            entities = wrapper.get("entities") or []
            next_cursor = wrapper.get("cursor")

            if not isinstance(entities, list):
                logger.warning("Unexpected entities shape for pets: %s", self._safe_preview(entities))
                break

            logger.info(f"Page {page}: Found {len(entities)} pets (total so far: {len(all_pets) + len(entities)})")

            for org_pet in entities:
                if not isinstance(org_pet, dict):
                    continue

                # Flatten structure - combine organization_pet and pet data
                pet_data = org_pet.get("pet", {})
                if pet_data:
                    # Add organization-level fields to pet data
                    pet_data["organization_id"] = org_pet.get("id")
                    pet_data["internal_id"] = org_pet.get("internal_id")
                    pet_data["organization_status"] = org_pet.get("status")
                    pet_data["adoption_fee"] = org_pet.get("adoption_fee")

                    # Extract image URLs from images array
                    images_data = pet_data.get("images", [])
                    if images_data and isinstance(images_data, list):
                        pet_data["images"] = [img.get("url") for img in images_data if isinstance(img, dict) and img.get("url")]
                    else:
                        pet_data["images"] = []

                    all_pets.append(pet_data)

            # Check if there are more pages
            if not next_cursor or len(entities) < limit:
                break

            cursor = next_cursor
            page += 1

            # Safety limit to prevent infinite loops
            if page > 50:
                logger.warning("Reached maximum page limit (50) for pets sync")
                break

        logger.info(f"Total pets fetched from Pawlytics: {len(all_pets)}")
        return all_pets

    async def health_check(self) -> bool:
        """
        Check if Pawlytics API is available.

        Returns:
            True if API is healthy, False otherwise
        """
        try:
            await self._ensure_authenticated()
            query = "query { __typename }"
            await self._execute_graphql(query)
            return True
        except Exception as e:
            logger.warning("Pawlytics health check failed: %s", e)
            return False

    @staticmethod
    def should_sync_application(app_data: Dict[str, Any]) -> bool:
        """
        Check if an application should be synced based on its status.

        Args:
            app_data: Application data from Pawlytics

        Returns:
            True if application should be synced
        """
        status = app_data.get("status", "")
        status_key = str(status).strip().upper()
        return status_key in ALLOWED_PAWLYTICS_STATUSES
