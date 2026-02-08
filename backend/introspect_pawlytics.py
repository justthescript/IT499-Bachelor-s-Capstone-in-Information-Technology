"""
Script to introspect Pawlytics GraphQL schema and find available queries.
"""
import asyncio
import json
from app.services.pawlytics.client import PawlyticsClient


async def main():
    client = PawlyticsClient()

    print("Authenticating with Pawlytics...")
    schema = await client.introspect_schema()

    if not schema:
        print("❌ Failed to introspect schema")
        return

    print("\n✅ Successfully introspected schema!\n")

    query_type = schema.get("queryType", {})
    fields = query_type.get("fields", [])

    print(f"Found {len(fields)} available queries:\n")

    # Look for application-related queries
    app_queries = []
    for field in fields:
        field_name = field.get("name", "")
        if "application" in field_name.lower() or "pet" in field_name.lower():
            app_queries.append(field)
            print(f"  📋 {field_name}")
            if field.get("description"):
                print(f"     Description: {field['description']}")

            args = field.get("args", [])
            if args:
                print(f"     Arguments:")
                for arg in args:
                    arg_name = arg.get("name")
                    arg_type = arg.get("type", {}).get("name", "Unknown")
                    print(f"       - {arg_name}: {arg_type}")

            return_type = field.get("type", {})
            print(f"     Returns: {return_type.get('name', 'Unknown')} ({return_type.get('kind', 'Unknown')})")
            print()

    if app_queries:
        print(f"\n💡 Found {len(app_queries)} application-related queries")
        print("\nFull details saved to pawlytics_schema.json")

        with open("pawlytics_schema.json", "w") as f:
            json.dump(app_queries, f, indent=2)
    else:
        print("\n⚠️ No application-related queries found. Dumping all queries:")
        for field in fields[:20]:  # Show first 20
            print(f"  - {field.get('name')}")

        with open("pawlytics_schema_all.json", "w") as f:
            json.dump(fields, f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
