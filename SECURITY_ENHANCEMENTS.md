# Session Security Enhancements

## Overview
Enhanced session security to prevent session hijacking, ensure sessions are invalidated on server restart, and implement industry-standard security practices.

## Security Improvements Implemented

### 1. **Server-Side Session Tracking** ✅
- Sessions are now stored in the database, not just in browser cookies
- Each session is validated against the database on every authenticated request
- Sessions can be individually revoked from the server side

**Database Tables Added:**
- `server_instance` - Tracks each server startup with a unique instance ID
- `user_sessions` - Stores active sessions with expiration and validation data

### 2. **Session Invalidation on Server Restart** ✅
- Each server restart generates a new instance ID
- Sessions from previous server instances are automatically invalidated
- **Result:** Users must re-login after server restarts (fixing the issue you reported)

### 3. **Session Expiration** ✅
- **Development:** 2 hours (7200 seconds)
- **Production:** 1 hour (3600 seconds)
- Expired sessions are automatically cleaned up
- Sessions are checked for expiration on every auth check

### 4. **Secure Session Cookies** ✅
- `HttpOnly` flag: Prevents JavaScript access to session cookies (XSS protection)
- `Secure` flag: Cookies only sent over HTTPS in production
- `SameSite=Lax`: CSRF protection by limiting cross-site cookie sending

**Configuration in `config.py`:**
```python
SESSION_COOKIE_SECURE = True      # HTTPS only (disabled in dev)
SESSION_COOKIE_HTTPONLY = True    # No JS access
SESSION_COOKIE_SAMESITE = 'Lax'   # CSRF protection
PERMANENT_SESSION_LIFETIME = 3600  # 1 hour timeout
```

### 5. **Session Token Hashing** ✅
- Each login generates a unique session token (SHA-256 hash of UUID)
- Tokens are stored in both browser cookie and database
- Token validation happens on every authenticated request

### 6. **Automatic Session Cleanup** ✅
- Expired sessions are removed from database automatically
- Cleanup runs on every auth check
- Prevents database bloat from old session records

## How It Works

### Login Flow:
1. User enters credentials
2. System validates credentials
3. System generates secure session token (SHA-256 hashed UUID)
4. Session stored in:
   - Browser cookie (encrypted, signed with SECRET_KEY)
   - Database (with user_id, instance_id, expiration)
5. User receives authenticated response

### Authentication Check Flow:
1. Browser sends session cookie with request
2. Server extracts session_token from cookie
3. Server validates token against database:
   - Checks if session exists
   - Checks if session expired
   - Checks if session belongs to current server instance
   - Updates last_activity timestamp
4. If valid: Request proceeds
5. If invalid: Session cleared, user must re-login

### Logout Flow:
1. User clicks logout
2. Server deletes session from database
3. Server clears browser session cookie
4. User redirected to login

### Server Restart Flow:
1. New server instance ID generated
2. Old sessions (with different instance_id) marked invalid
3. On next auth check:
   - Old session detected (instance_id mismatch)
   - Session deleted from database
   - User receives "session expired" message
   - User must re-login

## Testing the Security

### Test Session Invalidation on Restart:
1. Login to the application
2. Verify you can access protected pages
3. Restart the server: `./restart.sh`
4. Try to access a protected page or refresh
5. **Expected:** You should be logged out and need to re-login

### Test Session Expiration:
1. Login to the application
2. Wait for session lifetime (2 hours in dev)
3. Try to access a protected page
4. **Expected:** Session expired, must re-login

### Test Secure Cookies (Production):
1. Deploy to production with HTTPS
2. Check browser DevTools → Application → Cookies
3. **Expected:** Session cookie has `HttpOnly` and `Secure` flags

## Database Schema

### server_instance Table:
```sql
CREATE TABLE server_instance (
    id SERIAL PRIMARY KEY,
    instance_id VARCHAR(64) UNIQUE NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### user_sessions Table:
```sql
CREATE TABLE user_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    session_token VARCHAR(64) UNIQUE NOT NULL,
    instance_id VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

## Security Benefits

| Feature | Before | After |
|---------|--------|-------|
| Session persistence across restart | ✅ (security issue) | ❌ (secure) |
| Session expiration | ❌ | ✅ (1-2 hours) |
| Server-side validation | ❌ | ✅ |
| XSS protection (HttpOnly) | ❌ | ✅ |
| CSRF protection (SameSite) | ❌ | ✅ |
| HTTPS enforcement (production) | ❌ | ✅ |
| Session revocation capability | ❌ | ✅ |
| Automatic cleanup | ❌ | ✅ |

## Configuration Files Modified

1. **backend/config.py** - Added session security settings
2. **backend/database.py** - Added session management tables and functions
3. **backend/app.py** - Updated login/logout/auth-check to use server-side sessions

## API Changes

### Enhanced Endpoints:
- `POST /api/login` - Now creates server-side session
- `POST /api/logout` - Now deletes server-side session
- `GET /api/check-auth` - Now validates against database
- `POST /api/signup` - Now creates server-side session

### New Session Response:
When a session is invalid after server restart:
```json
{
  "authenticated": false,
  "error": "session_expired",
  "message": "Your session has expired. Please login again."
}
```

## Deployment Notes

### Environment Variables Required:
```bash
SECRET_KEY=<strong-random-key>
DATABASE_URL=<postgresql-connection-string>
FLASK_ENV=production  # For production security settings
```

### Production Checklist:
- [ ] Set strong SECRET_KEY (not the default)
- [ ] Enable HTTPS on production server
- [ ] Verify SESSION_COOKIE_SECURE is True
- [ ] Set appropriate PERMANENT_SESSION_LIFETIME
- [ ] Monitor session table size and cleanup

## Future Enhancements (Optional)

1. **Rate Limiting** - Prevent brute force login attempts
2. **Multi-Factor Authentication (MFA)** - Additional security layer
3. **Session Activity Logging** - Track login locations and devices
4. **Remember Me** - Optional extended session for trusted devices
5. **Concurrent Session Limits** - Limit active sessions per user
6. **IP Address Validation** - Bind sessions to IP addresses

## Conclusion

The session security has been significantly enhanced. Users will now be **automatically logged out when the server restarts**, and all sessions have proper expiration, validation, and security flags to prevent common web attacks.
