# RescueOps Threat Model

## Overview

This document outlines potential security threats to the RescueOps application and the mitigations in place.

## Assets

1. **User data**: Email addresses, names, passwords
2. **Application data**: Foster applicant information, internal notes
3. **Foster data**: Personal information, preferences, capacity
4. **Assignment data**: Foster-to-pet assignments
5. **Authentication tokens**: JWT access and refresh tokens
6. **API keys**: Pawlytics API key, SMTP credentials
7. **Database**: PostgreSQL containing all application data

## Threats and Mitigations

### 1. Authentication and Authorization

#### Threats
- **Brute force attacks** on login endpoint
- **Token theft** through XSS or network interception
- **Privilege escalation** by modifying role claims
- **Session hijacking**

#### Mitigations
- ✅ Rate limiting on auth endpoints (5 requests per 5 minutes)
- ✅ Bcrypt password hashing with strong work factor
- ✅ JWT tokens with short expiration (30 minutes for access, 7 days for refresh)
- ✅ Token type verification (access vs refresh)
- ✅ Role-based access control enforced on backend
- ✅ HTTPS enforced in production (security headers)
- ✅ HttpOnly cookies not used (JWT in localStorage - consider moving to httpOnly cookies for enhanced security)

#### Residual Risks
- ⚠️ JWT tokens stored in localStorage are vulnerable to XSS attacks
- ⚠️ No account lockout after multiple failed login attempts
- ⚠️ No MFA support

### 2. Data Protection

#### Threats
- **SQL injection** through user inputs
- **Data exposure** through API responses
- **Unauthorized data access** by low-privilege users
- **Data leakage** through logs

#### Mitigations
- ✅ SQLAlchemy ORM with parameterized queries
- ✅ Input validation using Pydantic models
- ✅ Role-based access control on all sensitive endpoints
- ✅ Passwords never logged or returned in API responses
- ✅ API tokens and secrets stored in environment variables
- ✅ Audit logging for sensitive operations

#### Residual Risks
- ⚠️ Internal notes may contain sensitive information without encryption at rest
- ⚠️ No field-level encryption for PII

### 3. Cross-Site Scripting (XSS)

#### Threats
- **Stored XSS** through user-generated content
- **Reflected XSS** through URL parameters
- **DOM-based XSS** in frontend

#### Mitigations
- ✅ React automatically escapes content
- ✅ Content Security Policy headers
- ✅ X-XSS-Protection header enabled
- ✅ Input validation on backend
- ✅ No dangerouslySetInnerHTML usage in frontend

#### Residual Risks
- ⚠️ User-provided JSON in preferences field could contain malicious data

### 4. Cross-Site Request Forgery (CSRF)

#### Threats
- **State-changing operations** executed without user consent
- **Privilege escalation** through CSRF

#### Mitigations
- ✅ JWT authentication (not vulnerable to CSRF when tokens are in Authorization header)
- ✅ SameSite cookie attribute (not applicable as we use JWT in localStorage)
- ✅ CORS properly configured

#### Residual Risks
- ⚠️ If tokens are moved to cookies, CSRF protection should be added

### 5. API Security

#### Threats
- **API abuse** through excessive requests
- **Data enumeration** through predictable IDs
- **Mass assignment** through unvalidated inputs
- **Information disclosure** through verbose error messages

#### Mitigations
- ✅ Rate limiting on authentication endpoints
- ✅ Pydantic models prevent mass assignment
- ✅ Generic error messages in production
- ✅ API authentication required for all sensitive endpoints
- ✅ Input validation on all endpoints

#### Residual Risks
- ⚠️ No rate limiting on non-auth endpoints
- ⚠️ Sequential integer IDs allow enumeration
- ⚠️ No request signing for API calls

### 6. Third-Party Integration (Pawlytics)

#### Threats
- **API key exposure**
- **Man-in-the-middle attacks**
- **Malicious data from API**
- **API availability issues**

#### Mitigations
- ✅ API keys stored in environment variables
- ✅ HTTPS for all API calls
- ✅ Retry logic with exponential backoff
- ✅ Timeout configuration
- ✅ Input validation on received data
- ✅ Application remains functional if Pawlytics is down

#### Residual Risks
- ⚠️ No signature verification on API responses
- ⚠️ Trusting all data from Pawlytics API

### 7. Email Security

#### Threats
- **Email spoofing**
- **SMTP credential theft**
- **Phishing through application emails**
- **Email content injection**

#### Mitigations
- ✅ SMTP credentials in environment variables
- ✅ TLS for SMTP connections
- ✅ Email templates controlled by application
- ✅ Communication logging
- ✅ Time-limited signed tokens for foster forms

#### Residual Risks
- ⚠️ No SPF/DKIM/DMARC configuration documented
- ⚠️ Email addresses not verified before sending

### 8. Foster Form Security

#### Threats
- **Token guessing** for foster forms
- **Token reuse** after form submission
- **Form spam**

#### Mitigations
- ✅ Cryptographically signed tokens (itsdangerous)
- ✅ 14-day token expiration
- ✅ Token tied to specific foster ID
- ✅ No authentication required (by design)

#### Residual Risks
- ⚠️ Tokens not invalidated after use
- ⚠️ No rate limiting on form submission
- ⚠️ No CAPTCHA protection

### 9. Infrastructure Security

#### Threats
- **Environment variable exposure**
- **Container escape**
- **Dependency vulnerabilities**
- **Unpatched software**

#### Mitigations
- ✅ .env files in .gitignore
- ✅ Non-root user in Docker containers
- ✅ Minimal base images (Alpine)
- ✅ Dependency pinning in requirements.txt and package.json
- ✅ CI/CD pipeline for testing

#### Residual Risks
- ⚠️ No automated dependency scanning
- ⚠️ No container image scanning
- ⚠️ No vulnerability alerts configured

### 10. Audit and Monitoring

#### Threats
- **Undetected security incidents**
- **Compliance violations**
- **Insider threats**

#### Mitigations
- ✅ Audit logging for all critical operations
- ✅ User, entity type, and action tracked
- ✅ Before/after state captured
- ✅ Communication logging
- ✅ Application logging

#### Residual Risks
- ⚠️ No real-time alerting on suspicious activity
- ⚠️ Logs not sent to external SIEM
- ⚠️ No log retention policy

## Security Recommendations

### High Priority
1. Move JWT tokens from localStorage to httpOnly cookies with CSRF protection
2. Implement rate limiting on all API endpoints
3. Add account lockout after failed login attempts
4. Implement automated dependency scanning (Dependabot, Snyk)
5. Add container image scanning to CI/CD

### Medium Priority
6. Implement MFA for admin accounts
7. Add CAPTCHA to foster form submission
8. Invalidate foster form tokens after use
9. Add field-level encryption for sensitive PII
10. Configure SPF/DKIM/DMARC for email

### Low Priority
11. Move to UUIDs instead of sequential IDs
12. Add request signing for Pawlytics API
13. Implement email address verification
14. Add real-time security alerting
15. Configure external log aggregation

## Compliance Considerations

### GDPR (if applicable)
- Right to access: API endpoints allow data retrieval
- Right to erasure: Implement soft delete or hard delete capability
- Data portability: Export functionality needed
- Consent management: Document consent for email communications

### CCPA (if applicable)
- Similar requirements to GDPR
- Disclosure of data collection practices needed

## Incident Response

In case of a security incident:

1. **Identify**: Detect and validate the incident
2. **Contain**: Isolate affected systems
3. **Eradicate**: Remove the threat
4. **Recover**: Restore normal operations
5. **Learn**: Document and improve

Emergency contacts and procedures should be documented separately.
