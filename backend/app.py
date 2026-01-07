from flask import Flask, request, jsonify, session, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import time
import json
import traceback
from backend.database import (
    get_connection, init_database, execute_query,
    create_session, validate_session, delete_session, cleanup_expired_sessions
)
from backend.auth import login_required, admin_required, verify_user, get_current_user
from backend.config import get_config
from backend.logger import (
    logger,
    log_api_call,
    log_authentication,
    log_database_operation,
    log_file_operation,
    log_course_operation,
    log_assignment_operation,
    log_session_activity,
    get_user_info
)

# Helper function for logging exceptions with stack traces
def log_exception(message, exception):
    """Log an exception with full stack trace for better debugging"""
    logger.error(f"{message}: {str(exception)}")
    logger.error(f"Stack trace:\n{traceback.format_exc()}")

# Get configuration
config = get_config()

# Initialize Flask app
app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.config.from_object(config)
app.secret_key = config.SECRET_KEY

logger.info(f"Flask app initialized | Config: {config.__class__.__name__}")

# Configure CORS
CORS(app,
     origins=config.CORS_ORIGINS,
     supports_credentials=True,
     allow_headers=['Content-Type'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

logger.info(f"CORS configured | Origins: {config.CORS_ORIGINS}")

# Create upload folder
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
logger.info(f"Upload folder ready: {config.UPLOAD_FOLDER}")

# ============= Middleware =============

@app.before_request
def before_request():
    """Log all incoming requests"""
    try:
        request.start_time = time.time()

        # Don't log static file requests
        if request.path.startswith('/static') or request.path.endswith(('.css', '.js', '.png', '.jpg', '.ico')):
            return

        # Get user info safely
        try:
            user_info = get_user_info()
            user_email = user_info.get('email', 'unknown')
        except:
            user_email = 'unknown'
            
        logger.debug(f"→ {request.method} {request.path} | User: {user_email} | IP: {request.remote_addr}")
    except Exception as e:
        # Don't let middleware errors break the request
        print(f"Before request middleware error: {str(e)}")
        print(f"Stack trace:\n{traceback.format_exc()}")
        request.start_time = time.time()  # Ensure this is set
        pass

@app.after_request
def after_request(response):
    """Log all outgoing responses"""
    try:
        # Don't log static file requests
        if request.path.startswith('/static') or request.path.endswith(('.css', '.js', '.png', '.jpg', '.ico')):
            return response

        # Calculate request duration
        if hasattr(request, 'start_time'):
            duration = (time.time() - request.start_time) * 1000  # Convert to ms
            
            # Get user info safely
            try:
                user_info = get_user_info()
                user_email = user_info.get('email', 'unknown')
            except:
                user_email = 'unknown'

            log_level = logger.info if response.status_code < 400 else logger.error
            log_level(
                f"← {request.method} {request.path} | "
                f"Status: {response.status_code} | "
                f"User: {user_email} | "
                f"Time: {duration:.2f}ms"
            )
    except Exception as e:
        # Don't let middleware errors break the response
        print(f"Middleware error: {str(e)}")
        print(f"Stack trace:\n{traceback.format_exc()}")
        pass

    return response

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS

# ============= Authentication Endpoints =============

@app.route('/api/login', methods=['POST'])
def login():
    """Enhanced login with serverless database persistence fixes"""
    try:
        data = request.json
        if not data:
            logger.warning("Login failed: No JSON data provided")
            return jsonify({'error': 'No data provided'}), 400
            
        email = data.get('email')
        password = data.get('password')

        logger.info(f"Login attempt for email: {email}")

        if not email or not password:
            logger.warning(f"Login failed: Missing credentials | Email: {email}")
            return jsonify({'error': 'Email and password required'}), 400

        # SERVERLESS FIX: Ensure database is initialized before auth
        try:
            from backend.database import ensure_tables_exist
            ensure_tables_exist()
            logger.info("Database tables verified for login")
        except Exception as db_error:
            logger.error(f"Database initialization failed during login: {str(db_error)}")
            logger.error(f"Stack trace:\n{traceback.format_exc()}")
            return jsonify({'error': 'Service temporarily unavailable'}), 503

        user = verify_user(email, password)
        if user:
            # Clear any existing session first
            session.clear()

            # Generate secure session token
            import uuid
            import hashlib
            session_token = hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()

            # Store in Flask session
            session['user_id'] = user['id']
            session['email'] = user['email']
            session['role'] = user['role']
            session['session_token'] = session_token
            session.permanent = True

            # Verify session was set correctly (serverless protection)
            if session.get('user_id') != user['id']:
                logger.error(f"Session verification failed for {email}")
                return jsonify({'error': 'Login failed due to session error'}), 500

            # Create server-side session in database
            try:
                create_session(user['id'], session_token, app.config['PERMANENT_SESSION_LIFETIME'])
            except Exception as e:
                logger.error(f"Failed to create server-side session: {str(e)}")
                session.clear()
                return jsonify({'error': 'Login failed due to session error'}), 500

            log_authentication('LOGIN', email, True)
            log_session_activity('START', f"User ID: {user['id']}, Role: {user['role']}")
            logger.info(f"✓ Login successful | User: {email} | Role: {user['role']} | ID: {user['id']}")

            return jsonify({
                'message': 'Login successful',
                'user': {
                    'id': user['id'],
                    'email': user['email'],
                    'role': user['role']
                }
            })
        else:
            log_authentication('LOGIN', email, False, 'Invalid credentials')
            logger.warning(f"✗ Login failed: Invalid credentials | Email: {email}")
            return jsonify({'error': 'Invalid credentials'}), 401
    
    except Exception as e:
        logger.error(f"Login error: {str(e)}", exc_info=True)
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        return jsonify({'error': 'Internal server error during login'}), 500

@app.route('/api/signup', methods=['POST'])
def signup():
    """Enhanced signup with serverless database persistence fixes"""
    try:
        data = request.json
        if not data:
            logger.warning("Signup failed: No JSON data provided")
            return jsonify({'error': 'No data provided'}), 400
            
        email = data.get('email')
        password = data.get('password')

        logger.info(f"Signup attempt for email: {email}")

        if not email or not password:
            logger.warning(f"Signup failed: Missing credentials | Email: {email}")
            return jsonify({'error': 'Email and password required'}), 400

        # Basic email validation
        if '@' not in email or '.' not in email:
            logger.warning(f"Signup failed: Invalid email format | Email: {email}")
            return jsonify({'error': 'Invalid email format'}), 400

        # SERVERLESS FIX: Ensure database is initialized before any operations
        try:
            from backend.database import ensure_tables_exist
            ensure_tables_exist()
            logger.info("Database tables verified for signup")
        except Exception as db_error:
            logger.error(f"Database initialization failed during signup: {str(db_error)}")
            logger.error(f"Stack trace:\n{traceback.format_exc()}")
            return jsonify({'error': 'Service temporarily unavailable'}), 503

        # Check if email already exists
        log_database_operation('SELECT', 'users', f'Check existing email: {email}')
        existing = execute_query('SELECT id FROM users WHERE email = %s', [email], fetch_one=True)
        if existing:
            log_authentication('SIGNUP', email, False, 'Email already registered')
            logger.warning(f"✗ Signup failed: Email already exists | Email: {email}")
            return jsonify({'error': 'Email already registered'}), 400

        # Create new student account
        from werkzeug.security import generate_password_hash
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        log_database_operation('INSERT', 'users', f'New student account: {email}')
        
        # PostgreSQL handles auto-increment IDs automatically
        execute_query('''
            INSERT INTO users (email, hashed_password, role)
            VALUES (%s, %s, 'student')
        ''', [email, hashed_password])
        
        # Get the new user ID
        user = execute_query('SELECT id FROM users WHERE email = %s', [email], fetch_one=True)
        user_id = user['id']

        # Clear any existing session first, then auto-login after signup
        session.clear()

        # Generate secure session token
        import uuid
        import hashlib
        session_token = hashlib.sha256(str(uuid.uuid4()).encode()).hexdigest()

        session['user_id'] = user_id
        session['email'] = email
        session['role'] = 'student'
        session['session_token'] = session_token
        session.permanent = True

        # Verify session was set correctly (serverless protection)
        if session.get('user_id') != user_id:
            logger.error(f"Session verification failed after signup for {email}")
            return jsonify({'error': 'Account created but login failed'}), 500

        # Create server-side session in database
        try:
            create_session(user_id, session_token, app.config['PERMANENT_SESSION_LIFETIME'])
        except Exception as e:
            logger.error(f"Failed to create server-side session: {str(e)}")
            session.clear()
            return jsonify({'error': 'Account created but login failed'}), 500

        log_authentication('SIGNUP', email, True)
        log_session_activity('START', f"New student account | User ID: {user_id}")
        logger.info(f"✓ Signup successful | User: {email} | ID: {user_id} | Auto-logged in")

        return jsonify({
            'message': 'Account created successfully',
            'user': {
                'id': user_id,
                'email': email,
                'role': 'student'
            }
        }), 201
    
    except Exception as e:
        log_exception("Signup error", e)
        return jsonify({'error': 'Internal server error during signup'}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    try:
        user_info = get_user_info()
        logger.info(f"Logout request | User: {user_info['email']}")

        # Delete server-side session if it exists
        session_token = session.get('session_token')
        if session_token:
            try:
                delete_session(session_token)
                logger.debug("Server-side session deleted")
            except Exception as e:
                logger.warning(f"Failed to delete server-side session: {str(e)}")

        log_session_activity('END', f"User logged out")
        session.clear()

        logger.info(f"✓ Logout successful | User: {user_info['email']}")
        return jsonify({'message': 'Logged out successfully'})

    except Exception as e:
        log_exception("Logout error", e)
        # Still clear session even if logging fails
        try:
            session_token = session.get('session_token')
            if session_token:
                delete_session(session_token)
            session.clear()
        except:
            pass
        return jsonify({'message': 'Logged out successfully'})

@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    """Check if user is authenticated - Enhanced with server-side session validation"""
    response_data = {'authenticated': False}

    try:
        # Clean up expired sessions periodically
        try:
            cleanup_expired_sessions()
        except:
            pass

        # Check if Flask session object exists
        if not hasattr(request, 'environ') or session is None:
            return jsonify(response_data), 200

        # Safely check session contents
        session_dict = None
        try:
            session_dict = dict(session)
        except:
            return jsonify(response_data), 200

        # Check if user_id and session_token exist in session
        if not session_dict or 'user_id' not in session_dict or 'session_token' not in session_dict:
            return jsonify(response_data), 200

        # Validate session token against database
        session_token = session_dict.get('session_token')
        try:
            validated_user_id = validate_session(session_token)
            if not validated_user_id:
                # Session invalid (expired, from old server instance, or doesn't exist)
                session.clear()
                return jsonify({
                    'authenticated': False,
                    'error': 'session_expired',
                    'message': 'Your session has expired. Please login again.'
                }), 200

            # Verify user_id matches
            if validated_user_id != session_dict.get('user_id'):
                logger.warning(f"Session user_id mismatch: session={session_dict.get('user_id')}, db={validated_user_id}")
                session.clear()
                return jsonify(response_data), 200
        except Exception as e:
            logger.error(f"Session validation error: {str(e)}")
            session.clear()
            return jsonify(response_data), 200
        
        # Extract values with multiple fallbacks
        user_id = None
        email = None
        role = None
        
        try:
            user_id = session_dict.get('user_id')
            email = session_dict.get('email') 
            role = session_dict.get('role')
        except:
            return jsonify(response_data), 200
        
        # Validate all required fields exist and are not None/empty
        if not user_id or not email or not role:
            try:
                session.clear()
            except:
                pass
            return jsonify(response_data), 200
        
        # Convert and validate user_id
        try:
            if isinstance(user_id, str):
                if not user_id.strip().isdigit():
                    try:
                        session.clear()
                    except:
                        pass
                    return jsonify(response_data), 200
                user_id = int(user_id.strip())
            elif not isinstance(user_id, int):
                try:
                    session.clear()
                except:
                    pass
                return jsonify(response_data), 200
        except:
            try:
                session.clear()
            except:
                pass
            return jsonify(response_data), 200
        
        # Validate email format (basic check)
        try:
            email = str(email).strip()
            if not email or '@' not in email or len(email) < 3:
                try:
                    session.clear()
                except:
                    pass
                return jsonify(response_data), 200
        except:
            try:
                session.clear()
            except:
                pass
            return jsonify(response_data), 200
        
        # Validate role
        try:
            role = str(role).strip().lower()
            if role not in ['admin', 'student']:
                try:
                    session.clear()
                except:
                    pass
                return jsonify(response_data), 200
        except:
            try:
                session.clear()
            except:
                pass
            return jsonify(response_data), 200
        
        # SERVERLESS FIX: Verify user still exists in database
        # This is critical for serverless environments where DB might be recreated
        try:
            db_user = execute_query(
                'SELECT id, email, role FROM users WHERE id = %s AND email = %s',
                [user_id, email],
                fetch_one=True
            )
            
            if not db_user:
                logger.warning(f"Session user not found in database (serverless restart?): {email} (ID: {user_id})")
                try:
                    session.clear()
                except:
                    pass
                return jsonify({
                    'authenticated': False,
                    'error': 'session_invalid',
                    'message': 'Session expired due to server restart. Please login again.'
                }), 200
                
            # Verify role matches
            if db_user['role'].lower() != role:
                logger.warning(f"Role mismatch for user {email}: session={role}, db={db_user['role']}")
                try:
                    session.clear()
                except:
                    pass
                return jsonify(response_data), 200
                
        except Exception as e:
            logger.error(f"Database check error during auth validation: {str(e)}")
            # If DB check fails, clear session to be safe
            try:
                session.clear()
            except:
                pass
            return jsonify(response_data), 200
        
        # All validations passed - construct response safely
        try:
            response_data = {
                'authenticated': True,
                'user': {
                    'id': user_id,
                    'email': email,
                    'role': role
                }
            }
            return jsonify(response_data), 200
        except:
            return jsonify({'authenticated': False}), 200
    
    except Exception as e:
        log_exception("Check-auth critical error", e)
        
        # Clear session as last resort
        try:
            if session:
                session.clear()
        except:
            pass
        
        # Return safe response
        return jsonify({'authenticated': False}), 200

@app.route('/api/check-auth-simple', methods=['GET'])
def check_auth_simple():
    """Ultra-simple auth check for debugging"""
    try:
        return jsonify({
            'authenticated': 'user_id' in session if session else False,
            'session_exists': session is not None,
            'debug': 'simple-endpoint-working'
        }), 200
    except:
        return jsonify({
            'authenticated': False,
            'session_exists': False,
            'debug': 'simple-endpoint-error'
        }), 200

@app.route('/api/debug-db', methods=['GET'])
def debug_db():
    """Debug database connectivity"""
    try:
        result = execute_query('SELECT COUNT(*) FROM users', fetch_one=True)
        return jsonify({
            'db_working': True,
            'user_count': result['count'] if result else 0,
            'debug': 'db-connection-ok'
        }), 200
    except Exception as e:
        return jsonify({
            'db_working': False,
            'error': str(e),
            'debug': 'db-connection-failed'
        }), 200

@app.route('/api/db-status', methods=['GET'])
@admin_required
def get_db_status():
    """Get database status and statistics (admin only)"""
    try:
        conn = get_connection()
        
        # Get database type info
        from backend.database import use_postgres
        
        # Get counts from all tables - PostgreSQL only
        # PostgreSQL database - get counts from all tables
        user_count = execute_query('SELECT COUNT(*) as count FROM users', fetch_one=True)['count']
        course_count = execute_query('SELECT COUNT(*) as count FROM courses', fetch_one=True)['count']
        assignment_count = execute_query('SELECT COUNT(*) as count FROM assigned_courses', fetch_one=True)['count']
        file_count = execute_query('SELECT COUNT(*) as count FROM files', fetch_one=True)['count']
        
        # PostgreSQL database info
        db_type = "PostgreSQL (Vercel)"
        db_path = os.environ.get('DATABASE_URL', 'Not configured')[:50] + "..."
        db_exists = True  # Assume exists if connection works
        db_size = "Managed by Vercel"
        persistent = True
        storage_info = {
            'type': 'external_postgres',
            'persistent': True,
            'sync_available': False
        }
        
        conn.close()
        
        # Determine status message - PostgreSQL only
        status_msg = '✅ Data persists in external PostgreSQL database'
        
        # Generate recommendations
        recommendations = []
        is_serverless = os.environ.get('VERCEL') == '1'
        if is_serverless:
            recommendations.append('PostgreSQL configured for serverless deployment')
        
        return jsonify({
            'database_type': db_type,
            'database_path': db_path,
            'database_exists': db_exists,
            'database_size': db_size,
            'is_serverless_env': is_serverless,
            'data_persistent': persistent,
            'storage_info': storage_info,
            'statistics': {
                'users': user_count,
                'courses': course_count,
                'assignments': assignment_count,
                'files': file_count
            },
            'status': status_msg,
            'recommendations': recommendations if recommendations else None
        })
        
    except Exception as e:
        logger.error(f"Database status error: {str(e)}")
        return jsonify({'error': f'Failed to get database status: {str(e)}'}), 500

@app.route('/api/db-sync', methods=['POST'])
@admin_required
def sync_database():
    """Database sync endpoint - PostgreSQL handles persistence automatically"""
    try:
        return jsonify({
            'message': 'PostgreSQL database is automatically persistent',
            'note': 'No manual sync required with Vercel PostgreSQL',
            'current_storage': 'PostgreSQL (Vercel)'
        }), 200
            
    except Exception as e:
        log_exception("Database sync check error", e)
        return jsonify({
            'message': 'PostgreSQL database is automatically persistent',
            'note': 'Vercel PostgreSQL handles persistence automatically'
        }), 200

@app.route('/api/me', methods=['GET'])
@login_required
def get_me():
    user = get_current_user()
    return jsonify({'user': user})

# ============= Course Endpoints =============

@app.route('/api/courses', methods=['GET'])
@login_required
def get_courses():
    """Get all courses (admin) or assigned courses (student)"""
    
    if session.get('role') == 'admin':
        # Admin sees all courses
        courses = execute_query('''
            SELECT c.id, c.title, c.description, c.content_richtext, c.lyrics, c.audio, c.created_at
            FROM courses c
            ORDER BY c.created_at DESC
        ''', fetch_all=True)
    else:
        # Students see only assigned courses
        courses = execute_query('''
            SELECT c.id, c.title, c.description, c.content_richtext, c.lyrics, c.audio, c.created_at
            FROM courses c
            JOIN assigned_courses ac ON c.id = ac.course_id
            WHERE ac.user_id = %s
            ORDER BY c.created_at DESC
        ''', [session['user_id']], fetch_all=True)

    # Get file count for each course
    course_list = []
    for course in courses or []:
        files = execute_query('''
            SELECT COUNT(*) as count FROM files WHERE course_id = %s
        ''', [course['id']], fetch_one=True)

        course_list.append({
            'id': course['id'],
            'title': course['title'],
            'description': course['description'],
            'content_richtext': course['content_richtext'],
            'lyrics': course['lyrics'],
            'audio': course['audio'],
            'created_at': str(course['created_at']),
            'file_count': files['count'] if files else 0
        })

    return jsonify({'courses': course_list})

@app.route('/api/courses/<int:course_id>', methods=['GET'])
@login_required
def get_course(course_id):
    """Get a single course with sections and files"""

    # Check if student has access to this course
    if session.get('role') == 'student':
        access = execute_query('''
            SELECT COUNT(*) as count FROM assigned_courses
            WHERE user_id = %s AND course_id = %s
        ''', [session['user_id'], course_id], fetch_one=True)

        if access['count'] == 0:
            return jsonify({'error': 'Access denied'}), 403

    course = execute_query('''
        SELECT id, title, description, content_richtext, lyrics, audio, created_at
        FROM courses
        WHERE id = %s
    ''', [course_id], fetch_one=True)

    if not course:
        return jsonify({'error': 'Course not found'}), 404

    # Get sections for this course
    sections = execute_query('''
        SELECT id, section_number, title, description, created_at
        FROM course_sections
        WHERE course_id = %s
        ORDER BY section_number
    ''', [course_id], fetch_all=True)

    # Get files for each section
    sections_with_files = []
    if sections:
        for section in sections:
            files = execute_query('''
                SELECT id, filename, file_path, file_type, description
                FROM files
                WHERE section_id = %s
                ORDER BY file_type, filename
            ''', [section['id']], fetch_all=True)

            # Separate files by type
            documents = [{
                'id': f['id'],
                'filename': f['filename'],
                'description': f.get('description', '')
            } for f in (files or []) if f.get('file_type') == 'document']

            audio = [{
                'id': f['id'],
                'filename': f['filename'],
                'description': f.get('description', '')
            } for f in (files or []) if f.get('file_type') == 'audio']

            sections_with_files.append({
                'id': section['id'],
                'section_number': section['section_number'],
                'title': section['title'],
                'description': section['description'],
                'documents': documents,
                'audio': audio
            })

    # Also get course-level files for backward compatibility
    course_files = execute_query('''
        SELECT id, filename, file_path, file_type, description
        FROM files
        WHERE course_id = %s AND section_id IS NULL
    ''', [course_id], fetch_all=True)

    result = {
        'id': course['id'],
        'title': course['title'],
        'description': course['description'],
        'content_richtext': course['content_richtext'],
        'lyrics': course['lyrics'],
        'audio': course['audio'],
        'created_at': str(course['created_at']),
        'sections': sections_with_files,
        'files': [{
            'id': f['id'],
            'filename': f['filename'],
            'file_type': f.get('file_type', 'document'),
            'description': f.get('description', '')
        } for f in (course_files or [])]
    }

    return jsonify({'course': result})

@app.route('/api/courses', methods=['POST'])
@admin_required
def create_course():
    """Create a new course (admin only)"""
    try:
        data = request.json
        title = data.get('title')
        description = data.get('description', '')
        content_richtext = data.get('content_richtext', '')
        lyrics = data.get('lyrics', '')
        audio = data.get('audio', '')

        logger.info(f"Creating new course | Title: {title}")
        logger.info(f"Course creation data: title='{title}', description='{description}', content_richtext='{content_richtext[:100] if content_richtext else None}', lyrics='{lyrics[:100] if lyrics else None}', audio='{audio[:100] if audio else None}'")

        if not title:
            logger.warning(f"Course creation failed: Title required")
            return jsonify({'error': 'Title is required'}), 400

        log_database_operation('INSERT', 'courses', f'Title: {title}')
        
        # PostgreSQL handles auto-increment IDs automatically
        execute_query('''
            INSERT INTO courses (title, description, content_richtext, lyrics, audio)
            VALUES (%s, %s, %s, %s, %s)
        ''', [title, description, content_richtext, lyrics, audio])
        
        # Get the newly created course ID
        course_result = execute_query('SELECT id FROM courses WHERE title = %s ORDER BY id DESC LIMIT 1', [title], fetch_one=True)
        course_id = course_result['id'] if course_result else None

        log_course_operation('CREATE', course_id, title)
        logger.info(f"✓ Course created successfully | ID: {course_id} | Title: {title}")

        return jsonify({'message': 'Course created', 'course_id': course_id}), 201
    
    except Exception as e:
        log_exception("Course creation error", e)
        return jsonify({'error': 'Internal server error during course creation'}), 500

@app.route('/api/courses/<int:course_id>', methods=['PUT'])
@admin_required
def update_course(course_id):
    """Update a course (admin only)"""
    data = request.json
    title = data.get('title')
    description = data.get('description')
    content_richtext = data.get('content_richtext')
    lyrics = data.get('lyrics')
    audio = data.get('audio')

    logger.info(f"Updating course | ID: {course_id} | New title: {title}")
    logger.info(f"Course update data: title='{title}', description='{description}', content_richtext='{content_richtext[:100] if content_richtext else None}', lyrics='{lyrics[:100] if lyrics else None}', audio='{audio[:100] if audio else None}'")

    # Check if course exists
    log_database_operation('SELECT', 'courses', f'Check course exists: {course_id}')
    course = execute_query('SELECT id FROM courses WHERE id = %s', [course_id], fetch_one=True)
    if not course:
        logger.warning(f"✗ Course update failed: Course not found | ID: {course_id}")
        return jsonify({'error': 'Course not found'}), 404

    log_database_operation('UPDATE', 'courses', f'Course ID: {course_id}')
    logger.info(f"Executing UPDATE with title='{title}', description='{description}', content_richtext length={len(content_richtext or '')}, lyrics length={len(lyrics or '')}, audio length={len(audio or '')}")
    
    try:
        # Execute the update
        execute_query('''
            UPDATE courses
            SET title = %s, description = %s, content_richtext = %s, lyrics = %s, audio = %s
            WHERE id = %s
        ''', [title, description, content_richtext, lyrics, audio, course_id])
        
        logger.info(f"Database UPDATE executed successfully")
        
        # Verify the update by reading back the data
        verify_result = execute_query('SELECT title, description, content_richtext, lyrics, audio FROM courses WHERE id = %s', [course_id], fetch_one=True)
        if verify_result:
            logger.info(f"Verification: title='{verify_result['title']}', description='{verify_result['description']}', content_richtext length={len(verify_result['content_richtext'] or '')}, lyrics length={len(verify_result['lyrics'] or '')}, audio length={len(verify_result['audio'] or '')}")
        else:
            logger.error(f"Verification failed: Course {course_id} not found after update")
        
    except Exception as e:
        logger.error(f"Database update failed: {str(e)}")
        return jsonify({'error': 'Failed to update course'}), 500

    log_course_operation('UPDATE', course_id, title)
    logger.info(f"✓ Course updated successfully | ID: {course_id} | Title: {title}")

    return jsonify({'message': 'Course updated'})

@app.route('/api/courses/<int:course_id>', methods=['DELETE'])
@admin_required
def delete_course(course_id):
    """Delete a course (admin only)"""
    logger.info(f"Deleting course | ID: {course_id}")

    try:
        # First, check if course exists
        course = execute_query('SELECT title FROM courses WHERE id = %s', [course_id], fetch_one=True)
        if not course:
            logger.warning(f"✗ Course not found | ID: {course_id}")
            return jsonify({'error': 'Course not found'}), 404

        # Delete course files from filesystem
        log_database_operation('SELECT', 'files', f'Get files for course: {course_id}')
        files = execute_query('SELECT id, file_path FROM files WHERE course_id = %s', [course_id], fetch_all=True)
        for file in files or []:
            try:
                if os.path.exists(file['file_path']):
                    os.remove(file['file_path'])
                    log_file_operation('DELETE', file['file_path'], f'Course deletion cleanup')
                    logger.debug(f"Deleted file: {file['file_path']}")
            except Exception as e:
                logger.warning(f"Failed to delete file: {file['file_path']} | Error: {str(e)}")

        # Delete related records first (in correct order to avoid foreign key constraints)
        
        # 1. Delete files from database
        log_database_operation('DELETE', 'files', f'All files for course: {course_id}')
        execute_query('DELETE FROM files WHERE course_id = %s', [course_id])
        
        # 2. Delete course assignments
        log_database_operation('DELETE', 'assigned_courses', f'All assignments for course: {course_id}')
        execute_query('DELETE FROM assigned_courses WHERE course_id = %s', [course_id])
        
        # 3. Finally delete the course
        log_database_operation('DELETE', 'courses', f'Course ID: {course_id}')
        execute_query('DELETE FROM courses WHERE id = %s', [course_id])

        log_course_operation('DELETE', course_id)
        logger.info(f"✓ Course deleted successfully | ID: {course_id} | Title: {course['title']}")

        return jsonify({'message': 'Course deleted successfully'})
        
    except Exception as e:
        logger.error(f"✗ Failed to delete course | ID: {course_id} | Error: {str(e)}")
        return jsonify({'error': f'Failed to delete course: {str(e)}'}), 500

# ============= Course Section Endpoints =============

@app.route('/api/courses/<int:course_id>/sections', methods=['POST'])
@admin_required
def create_section(course_id):
    """Create a new section for a course (admin only)"""
    logger.info(f"Creating section for course | Course ID: {course_id}")

    try:
        data = request.get_json()
        section_number = data.get('section_number')
        title = data.get('title')
        description = data.get('description', '')

        if not title:
            return jsonify({'error': 'Section title is required'}), 400

        # Auto-increment section_number if not provided
        if not section_number:
            result = execute_query(
                'SELECT COALESCE(MAX(section_number), 0) + 1 as next_number FROM course_sections WHERE course_id = %s',
                [course_id],
                fetch_one=True
            )
            section_number = result['next_number']

        log_database_operation('INSERT', 'course_sections', f'Course: {course_id}, Section: {section_number}')
        result = execute_query('''
            INSERT INTO course_sections (course_id, section_number, title, description)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        ''', [course_id, section_number, title, description], fetch_one=True)

        section_id = result['id']
        logger.info(f"✓ Section created | Course ID: {course_id} | Section ID: {section_id}")

        return jsonify({'message': 'Section created successfully', 'section_id': section_id}), 201

    except Exception as e:
        logger.error(f"✗ Failed to create section | Course ID: {course_id} | Error: {str(e)}")
        return jsonify({'error': f'Failed to create section: {str(e)}'}), 500

@app.route('/api/courses/<int:course_id>/sections/<int:section_id>', methods=['PUT'])
@admin_required
def update_section(course_id, section_id):
    """Update a course section (admin only)"""
    logger.info(f"Updating section | Course ID: {course_id} | Section ID: {section_id}")

    try:
        data = request.get_json()
        title = data.get('title')
        description = data.get('description', '')

        if not title:
            return jsonify({'error': 'Section title is required'}), 400

        # Verify section belongs to this course
        section = execute_query(
            'SELECT id FROM course_sections WHERE id = %s AND course_id = %s',
            [section_id, course_id],
            fetch_one=True
        )

        if not section:
            return jsonify({'error': 'Section not found'}), 404

        log_database_operation('UPDATE', 'course_sections', f'Section ID: {section_id}')
        execute_query('''
            UPDATE course_sections
            SET title = %s, description = %s
            WHERE id = %s
        ''', [title, description, section_id])

        logger.info(f"✓ Section updated | Section ID: {section_id}")
        return jsonify({'message': 'Section updated successfully'})

    except Exception as e:
        logger.error(f"✗ Failed to update section | Section ID: {section_id} | Error: {str(e)}")
        return jsonify({'error': f'Failed to update section: {str(e)}'}), 500

@app.route('/api/courses/<int:course_id>/sections/<int:section_id>', methods=['DELETE'])
@admin_required
def delete_section(course_id, section_id):
    """Delete a course section (admin only)"""
    logger.info(f"Deleting section | Course ID: {course_id} | Section ID: {section_id}")

    try:
        # Verify section belongs to this course
        section = execute_query(
            'SELECT id, title FROM course_sections WHERE id = %s AND course_id = %s',
            [section_id, course_id],
            fetch_one=True
        )

        if not section:
            return jsonify({'error': 'Section not found'}), 404

        # Delete section files from filesystem
        files = execute_query(
            'SELECT id, file_path FROM files WHERE section_id = %s',
            [section_id],
            fetch_all=True
        )

        for file in files or []:
            try:
                if os.path.exists(file['file_path']):
                    os.remove(file['file_path'])
                    log_file_operation('DELETE', file['file_path'], f'Section deletion cleanup')
            except Exception as e:
                logger.warning(f"Failed to delete file: {file['file_path']} | Error: {str(e)}")

        # Delete files from database (cascade will handle this, but explicit for logging)
        log_database_operation('DELETE', 'files', f'All files for section: {section_id}')
        execute_query('DELETE FROM files WHERE section_id = %s', [section_id])

        # Delete the section
        log_database_operation('DELETE', 'course_sections', f'Section ID: {section_id}')
        execute_query('DELETE FROM course_sections WHERE id = %s', [section_id])

        logger.info(f"✓ Section deleted | Section ID: {section_id} | Title: {section['title']}")
        return jsonify({'message': 'Section deleted successfully'})

    except Exception as e:
        logger.error(f"✗ Failed to delete section | Section ID: {section_id} | Error: {str(e)}")
        return jsonify({'error': f'Failed to delete section: {str(e)}'}), 500

# ============= Assignment Endpoints =============

@app.route('/api/students', methods=['GET'])
@admin_required
def get_students():
    """Get all students (admin only)"""
    students = execute_query('''
        SELECT id, email
        FROM users
        WHERE role = 'student'
        ORDER BY email
    ''', fetch_all=True)

    # Handle case where no students exist
    if not students:
        students = []

    return jsonify({'students': [{'id': s['id'], 'email': s['email']} for s in students]})

@app.route('/api/courses/<int:course_id>/assignments', methods=['GET'])
@admin_required
def get_course_assignments(course_id):
    """Get students assigned to a course (admin only)"""
    assignments = execute_query('''
        SELECT u.id, u.email
        FROM users u
        JOIN assigned_courses ac ON u.id = ac.user_id
        WHERE ac.course_id = %s
    ''', [course_id], fetch_all=True)

    # Handle case where no assignments exist
    if not assignments:
        assignments = []

    return jsonify({'students': [{'id': s['id'], 'email': s['email']} for s in assignments]})

@app.route('/api/courses/<int:course_id>/assign', methods=['POST'])
@admin_required
def assign_course(course_id):
    """Assign a course to students (admin only)"""
    data = request.json
    student_ids = data.get('student_ids', [])

    logger.info(f"Assigning course | Course ID: {course_id} | Students: {len(student_ids)}")

    # First, remove all existing assignments for this course
    log_database_operation('DELETE', 'assigned_courses', f'Clear existing assignments for course: {course_id}')
    execute_query('DELETE FROM assigned_courses WHERE course_id = %s', [course_id])

    # If no students selected, just clear assignments and return
    if not student_ids:
        logger.info(f"✓ All assignments cleared | Course ID: {course_id}")
        return jsonify({'message': 'All assignments cleared'})

    # Add new assignments
    assigned_count = 0
    for student_id in student_ids:
        try:
            log_database_operation('INSERT', 'assigned_courses', f'Student: {student_id}, Course: {course_id}')
            
            # PostgreSQL uses sequences for auto-increment IDs
            execute_query('''
                INSERT INTO assigned_courses (user_id, course_id)
                VALUES (%s, %s)
            ''', [student_id, course_id])
            
            assigned_count += 1
        except Exception as e:
            logger.debug(f"Skip assignment (may already exist): Student {student_id} to Course {course_id}")

    log_assignment_operation(course_id, student_ids, 'assign')
    logger.info(f"✓ Course assigned successfully | Course ID: {course_id} | Assigned: {assigned_count} students")

    return jsonify({'message': 'Course assigned successfully'})

# ============= File Upload Endpoints =============

@app.route('/api/courses/<int:course_id>/upload', methods=['POST'])
@admin_required
def upload_file(course_id):
    """Upload a file to Vercel Blob storage for a course (admin only)"""
    from backend.blob_storage import upload_to_vercel_blob
    logger.info(f"File upload request for course ID: {course_id}")

    if 'file' not in request.files:
        logger.warning(f"File upload failed: No file provided | Course ID: {course_id}")
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    description = request.form.get('description', '')
    file_type = request.form.get('file_type', 'document')  # 'document' or 'audio'

    if file.filename == '':
        logger.warning(f"File upload failed: Empty filename | Course ID: {course_id}")
        return jsonify({'error': 'No file selected'}), 400

    if file and allowed_file(file.filename):
        try:
            # Upload to Vercel Blob
            filename = secure_filename(file.filename)
            import time
            unique_filename = f"{int(time.time())}_{filename}"

            blob_result = upload_to_vercel_blob(file.stream, unique_filename)
            blob_url = blob_result['url']

            log_file_operation('UPLOAD', file.filename, f'Course ID: {course_id}, Blob URL: {blob_url}')

            # Save file info to database
            log_database_operation('INSERT', 'files', f'File: {file.filename}, Course: {course_id}')

            execute_query('''
                INSERT INTO files (course_id, filename, file_path, file_type, description)
                VALUES (%s, %s, %s, %s, %s)
            ''', [course_id, file.filename, blob_url, file_type, description])

            # Get the inserted file ID
            file_result = execute_query('SELECT MAX(id) as id FROM files', fetch_one=True)
            file_id = file_result['id']

            logger.info(f"✓ File uploaded to Vercel Blob | File: {file.filename} | Course ID: {course_id}")

            return jsonify({
                'message': 'File uploaded successfully',
                'file': {
                    'id': file_id,
                    'filename': file.filename,
                    'file_path': blob_url,
                    'file_type': file_type,
                    'description': description
                }
            }), 201
        except Exception as e:
            logger.error(f"✗ File upload failed: {str(e)}")
            return jsonify({'error': f'Upload failed: {str(e)}'}), 500
    else:
        logger.warning(f"✗ File upload failed: File type not allowed | File: {file.filename} | Course ID: {course_id}")
        return jsonify({'error': 'File type not allowed'}), 400

@app.route('/api/courses/<int:course_id>/sections/<int:section_id>/upload', methods=['POST'])
@admin_required
def upload_section_file(course_id, section_id):
    """Upload a file for a course section (admin only)"""
    logger.info(f"File upload request for section | Course ID: {course_id} | Section ID: {section_id}")

    if 'file' not in request.files:
        logger.warning(f"File upload failed: No file provided | Section ID: {section_id}")
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    file_type = request.form.get('file_type', 'document')  # 'document' or 'audio'

    if file.filename == '':
        logger.warning(f"File upload failed: Empty filename | Section ID: {section_id}")
        return jsonify({'error': 'No file selected'}), 400

    # Verify section exists and belongs to course
    section = execute_query(
        'SELECT id FROM course_sections WHERE id = %s AND course_id = %s',
        [section_id, course_id],
        fetch_one=True
    )

    if not section:
        return jsonify({'error': 'Section not found'}), 404

    # If uploading audio, check if section already has an audio file
    if file_type == 'audio':
        existing_audio = execute_query(
            'SELECT id FROM files WHERE section_id = %s AND file_type = %s',
            [section_id, 'audio'],
            fetch_one=True
        )
        if existing_audio:
            return jsonify({'error': 'Section already has an audio file. Delete it first.'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to avoid filename conflicts
        import time
        filename = f"{int(time.time())}_{filename}"
        filepath = os.path.join(config.UPLOAD_FOLDER, filename)

        # Ensure upload folder exists
        os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)

        # Save file
        file.save(filepath)
        file_size = os.path.getsize(filepath)
        log_file_operation('UPLOAD', file.filename, f'Section ID: {section_id}, Type: {file_type}, Size: {file_size} bytes')

        # Save file info to database
        log_database_operation('INSERT', 'files', f'File: {file.filename}, Section: {section_id}')

        result = execute_query('''
            INSERT INTO files (course_id, section_id, filename, file_path, file_type)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        ''', [course_id, section_id, file.filename, filepath, file_type], fetch_one=True)

        file_id = result['id']

        logger.info(f"✓ File uploaded successfully | File: {file.filename} | Section ID: {section_id} | Type: {file_type} | Size: {file_size} bytes")

        return jsonify({
            'message': 'File uploaded',
            'file': {
                'id': file_id,
                'filename': file.filename,
                'file_path': filepath,
                'file_type': file_type
            }
        }), 201
    else:
        logger.warning(f"✗ File upload failed: File type not allowed | File: {file.filename} | Section ID: {section_id}")
        return jsonify({'error': 'File type not allowed'}), 400

@app.route('/api/files/<int:file_id>', methods=['DELETE'])
@admin_required
def delete_file(file_id):
    """Delete a file (admin only)"""
    logger.info(f"File deletion request | File ID: {file_id}")

    log_database_operation('SELECT', 'files', f'Get file path for ID: {file_id}')
    file = execute_query('SELECT file_path FROM files WHERE id = %s', [file_id], fetch_one=True)

    if not file:
        logger.warning(f"✗ File deletion failed: File not found | File ID: {file_id}")
        return jsonify({'error': 'File not found'}), 404

    file_path = file['file_path']

    # Delete file from storage
    try:
        if file_path.startswith('https://'):
            # Delete from Vercel Blob
            from backend.blob_storage import delete_from_vercel_blob
            delete_from_vercel_blob(file_path)
            log_file_operation('DELETE', file_path, f'File ID: {file_id} (Vercel Blob)')
            logger.debug(f"File deleted from Vercel Blob: {file_path}")
        else:
            # Delete from local filesystem
            os.remove(file_path)
            log_file_operation('DELETE', file_path, f'File ID: {file_id}')
            logger.debug(f"File deleted from filesystem: {file_path}")
    except Exception as e:
        logger.warning(f"Failed to delete file from storage: {file_path} | Error: {str(e)}")

    # Delete from database
    log_database_operation('DELETE', 'files', f'File ID: {file_id}')
    execute_query('DELETE FROM files WHERE id = %s', [file_id])

    logger.info(f"✓ File deleted successfully | File ID: {file_id} | Path: {file_path}")

    return jsonify({'message': 'File deleted'})

@app.route('/api/files/<int:file_id>/url', methods=['GET'])
@login_required
def get_file_url(file_id):
    """Get file URL for proxied access"""
    file = execute_query('''
        SELECT f.file_path, f.filename, f.course_id, f.file_type
        FROM files f
        WHERE f.id = %s
    ''', [file_id], fetch_one=True)

    if not file:
        return jsonify({'error': 'File not found'}), 404

    # Check if student has access to this course
    if session.get('role') == 'student':
        access = execute_query('''
            SELECT COUNT(*) as count FROM assigned_courses
            WHERE user_id = %s AND course_id = %s
        ''', [session['user_id'], file['course_id']], fetch_one=True)

        if access['count'] == 0:
            return jsonify({'error': 'Access denied'}), 403

    # Return proxy URL instead of direct blob URL
    return jsonify({'url': f'/api/files/{file_id}/view'})

@app.route('/api/files/<int:file_id>/view', methods=['GET'])
@login_required
def view_file(file_id):
    """Proxy file from Vercel Blob with inline content disposition"""
    import requests

    file = execute_query('''
        SELECT f.file_path, f.filename, f.course_id, f.file_type
        FROM files f
        WHERE f.id = %s
    ''', [file_id], fetch_one=True)

    if not file:
        return jsonify({'error': 'File not found'}), 404

    # Check if student has access to this course
    if session.get('role') == 'student':
        access = execute_query('''
            SELECT COUNT(*) as count FROM assigned_courses
            WHERE user_id = %s AND course_id = %s
        ''', [session['user_id'], file['course_id']], fetch_one=True)

        if access['count'] == 0:
            return jsonify({'error': 'Access denied'}), 403

    try:
        file_path = file['file_path']

        # If it's a Vercel Blob URL, fetch and proxy it
        if file_path.startswith('https://'):
            # Fetch file from Vercel Blob
            response = requests.get(file_path, stream=True)

            if response.status_code != 200:
                return jsonify({'error': 'Failed to fetch file'}), 500

            # Determine MIME type
            filename = file['filename'].lower()
            if filename.endswith('.pdf'):
                mimetype = 'application/pdf'
            elif filename.endswith('.mp3'):
                mimetype = 'audio/mpeg'
            elif filename.endswith('.mp4'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.wav'):
                mimetype = 'audio/wav'
            elif filename.endswith('.ogg'):
                mimetype = 'audio/ogg'
            elif filename.endswith('.m4a'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.aac'):
                mimetype = 'audio/aac'
            elif filename.endswith('.flac'):
                mimetype = 'audio/flac'
            else:
                mimetype = response.headers.get('Content-Type', 'application/octet-stream')

            # Stream the file back with inline disposition
            from flask import Response
            return Response(
                response.iter_content(chunk_size=8192),
                mimetype=mimetype,
                headers={
                    'Content-Disposition': 'inline',
                    'Cache-Control': 'public, max-age=31536000'
                }
            )
        else:
            # Local file - serve directly
            filename = file['filename'].lower()
            is_pdf = filename.endswith('.pdf')
            is_audio = filename.endswith(('.mp3', '.mp4', '.wav', '.ogg', '.m4a', '.aac', '.flac'))

            mimetype = None
            if is_pdf:
                mimetype = 'application/pdf'
            elif filename.endswith('.mp3'):
                mimetype = 'audio/mpeg'
            elif filename.endswith('.mp4'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.wav'):
                mimetype = 'audio/wav'
            elif filename.endswith('.ogg'):
                mimetype = 'audio/ogg'
            elif filename.endswith('.m4a'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.aac'):
                mimetype = 'audio/aac'
            elif filename.endswith('.flac'):
                mimetype = 'audio/flac'

            return send_file(
                file_path,
                as_attachment=False,
                download_name=file['filename'],
                mimetype=mimetype
            )
    except Exception as e:
        logger.error(f"File view error | File ID: {file_id} | Error: {str(e)}")
        return jsonify({'error': 'Failed to load file'}), 500

@app.route('/api/files/<int:file_id>/download', methods=['GET'])
@login_required
def download_file(file_id):
    """Download a file"""
    file = execute_query('''
        SELECT f.file_path, f.filename, f.course_id, f.file_type
        FROM files f
        WHERE f.id = %s
    ''', [file_id], fetch_one=True)

    if not file:
        return jsonify({'error': 'File not found'}), 404

    # Check if student has access to this course
    if session.get('role') == 'student':
        access = execute_query('''
            SELECT COUNT(*) as count FROM assigned_courses
            WHERE user_id = %s AND course_id = %s
        ''', [session['user_id'], file['course_id']], fetch_one=True)

        if access['count'] == 0:
            return jsonify({'error': 'Access denied'}), 403

    try:
        file_path = file['file_path']

        # Check if file is stored on Vercel Blob (URL starts with https://)
        if file_path.startswith('https://'):
            # Redirect to Vercel Blob URL
            from flask import redirect
            return redirect(file_path)
        else:
            # Legacy: Serve from local filesystem
            # Determine if file should be displayed inline (PDFs, audio) or downloaded
            filename = file['filename'].lower()
            is_pdf = filename.endswith('.pdf')
            is_audio = filename.endswith(('.mp3', '.mp4', '.wav', '.ogg', '.m4a', '.aac', '.flac'))

            # For PDFs and audio, display inline; for others, download
            as_attachment = not (is_pdf or is_audio)

            # Set appropriate MIME type
            mimetype = None
            if is_pdf:
                mimetype = 'application/pdf'
            elif filename.endswith('.mp3'):
                mimetype = 'audio/mpeg'
            elif filename.endswith('.mp4'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.wav'):
                mimetype = 'audio/wav'
            elif filename.endswith('.ogg'):
                mimetype = 'audio/ogg'
            elif filename.endswith('.m4a'):
                mimetype = 'audio/mp4'
            elif filename.endswith('.aac'):
                mimetype = 'audio/aac'
            elif filename.endswith('.flac'):
                mimetype = 'audio/flac'

            return send_file(
                file['file_path'],
                as_attachment=as_attachment,
                download_name=file['filename'],
                mimetype=mimetype
            )
    except Exception as e:
        logger.error(f"File download error | File ID: {file_id} | Error: {str(e)}")
        return jsonify({'error': 'File not found on server'}), 404

# ============= AI Translation Routes =============

@app.route('/api/ai/translate', methods=['POST'])
@login_required
def ai_translate():
    """Translate English text to Sanskrit using AI"""
    try:
        # Check if AI chat feature is enabled
        try:
            feature_setting = execute_query(
                "SELECT enabled FROM feature_settings WHERE feature_name = 'sanskrit_ai_chat'",
                fetch_one=True
            )
            if feature_setting and not feature_setting['enabled']:
                logger.warning(f"AI chat disabled - Translation blocked | User: {session.get('email')}")
                return jsonify({'error': 'AI chat feature is currently disabled'}), 403
        except Exception as e:
            logger.warning(f"Failed to check feature setting: {str(e)}")
            # Continue anyway if setting check fails (fail open for backward compatibility)

        data = request.get_json()
        english_text = data.get('text', '').strip()

        if not english_text:
            return jsonify({'error': 'Text is required'}), 400

        logger.info(f"Translation request | User: {session.get('email')} | Text: {english_text}")

        # Check if OpenAI API key is configured
        openai_key = os.environ.get('OPENAI_API_KEY')

        if openai_key:
            # Use OpenAI API for translation
            try:
                import openai
                openai.api_key = openai_key

                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a Sanskrit language expert. Translate the given English word or phrase to Sanskrit (Devanagari script). Provide only the Sanskrit translation without any explanation. If the word is a proper noun, provide the closest Sanskrit transliteration."
                        },
                        {
                            "role": "user",
                            "content": f"Translate to Sanskrit: {english_text}"
                        }
                    ],
                    temperature=0.3,
                    max_tokens=100
                )

                sanskrit_text = response.choices[0].message.content.strip()

                logger.info(f"✓ Translation successful | English: {english_text} | Sanskrit: {sanskrit_text}")

                return jsonify({
                    'sanskrit': sanskrit_text,
                    'english': english_text,
                    'method': 'openai'
                })

            except Exception as e:
                logger.error(f"OpenAI translation error: {str(e)}")
                # Fall back to dictionary-based translation
                return fallback_translation(english_text)
        else:
            # Use dictionary-based translation (fallback)
            return fallback_translation(english_text)

    except Exception as e:
        logger.error(f"Translation error: {str(e)}")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        return jsonify({'error': 'Translation failed'}), 500

def fallback_translation(english_text):
    """Fallback translation using database + basic English-Sanskrit dictionary"""
    # Convert to lowercase for matching
    text_lower = english_text.lower().strip()

    # First, check database dictionary
    try:
        db_word = execute_query(
            'SELECT sanskrit_word FROM sanskrit_dictionary WHERE LOWER(english_word) = %s',
            [text_lower],
            fetch_one=True
        )
        if db_word:
            sanskrit = db_word['sanskrit_word']
            logger.info(f"✓ Database dictionary translation | English: {english_text} | Sanskrit: {sanskrit}")
            return jsonify({
                'sanskrit': sanskrit,
                'english': english_text,
                'method': 'database_dictionary'
            })
    except Exception as e:
        logger.warning(f"Database dictionary lookup failed: {str(e)}")

    # Fallback to built-in dictionary
    dictionary = {
        'hello': 'नमस्ते',
        'namaste': 'नमस्ते',
        'thank you': 'धन्यवाद',
        'thanks': 'धन्यवाद',
        'peace': 'शान्ति',
        'love': 'प्रेम',
        'knowledge': 'ज्ञान',
        'wisdom': 'प्रज्ञा',
        'truth': 'सत्य',
        'water': 'जल',
        'fire': 'अग्नि',
        'earth': 'पृथ्वी',
        'sky': 'आकाश',
        'sun': 'सूर्य',
        'moon': 'चन्द्र',
        'om': 'ॐ',
        'teacher': 'गुरु',
        'guru': 'गुरु',
        'student': 'शिष्य',
        'meditation': 'ध्यान',
        'yoga': 'योग',
        'god': 'देव',
        'goddess': 'देवी',
        'mother': 'माता',
        'father': 'पिता',
        'friend': 'मित्र',
        'good': 'शुभ',
        'beautiful': 'सुन्दर',
        'welcome': 'स्वागतम्',
        'prayer': 'प्रार्थना',
        'blessing': 'आशीर्वाद',
        'joy': 'आनन्द',
        'happiness': 'सुख',
    }

    # Check if word exists in built-in dictionary
    if text_lower in dictionary:
        sanskrit = dictionary[text_lower]
        logger.info(f"✓ Built-in dictionary translation | English: {english_text} | Sanskrit: {sanskrit}")
        return jsonify({
            'sanskrit': sanskrit,
            'english': english_text,
            'method': 'builtin_dictionary'
        })
    else:
        # If not in any dictionary, return a helpful message
        logger.info(f"Word not found in dictionary: {english_text}")
        return jsonify({
            'sanskrit': 'शब्द नहीं मिला',
            'english': english_text,
            'method': 'not_found',
            'message': f"The word '{english_text}' is not in our dictionary yet. Please try common words or ask an admin to add it."
        })

# ============= Dictionary Management Routes (Admin Only) =============

@app.route('/api/dictionary', methods=['GET'])
@login_required
def get_dictionary():
    """Get all dictionary entries"""
    try:
        # Get search/filter parameters
        category = request.args.get('category')
        search = request.args.get('search')

        # Build query
        query = '''
            SELECT d.*, u.email as added_by_email
            FROM sanskrit_dictionary d
            LEFT JOIN users u ON d.added_by = u.id
        '''
        params = []
        conditions = []

        if category:
            conditions.append('d.category = %s')
            params.append(category)

        if search:
            conditions.append('(LOWER(d.english_word) LIKE %s OR LOWER(d.sanskrit_word) LIKE %s)')
            search_param = f'%{search.lower()}%'
            params.extend([search_param, search_param])

        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)

        query += ' ORDER BY d.english_word ASC'

        entries = execute_query(query, params if params else None)

        return jsonify({'entries': entries})

    except Exception as e:
        logger.error(f"Get dictionary error: {str(e)}")
        return jsonify({'error': 'Failed to fetch dictionary'}), 500

@app.route('/api/dictionary', methods=['POST'])
@admin_required
def add_dictionary_entry():
    """Add new dictionary entry (admin only)"""
    try:
        data = request.get_json()
        english_word = data.get('english_word', '').strip().lower()
        sanskrit_word = data.get('sanskrit_word', '').strip()
        transliteration = data.get('transliteration', '').strip()
        meaning = data.get('meaning', '').strip()
        category = data.get('category', 'general').strip()

        if not english_word or not sanskrit_word:
            return jsonify({'error': 'English word and Sanskrit word are required'}), 400

        # Check if word already exists
        existing = execute_query(
            'SELECT id FROM sanskrit_dictionary WHERE LOWER(english_word) = %s',
            [english_word],
            fetch_one=True
        )

        if existing:
            return jsonify({'error': 'This English word already exists in the dictionary'}), 409

        # Add entry
        result = execute_query('''
            INSERT INTO sanskrit_dictionary
            (english_word, sanskrit_word, transliteration, meaning, category, added_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        ''', [english_word, sanskrit_word, transliteration, meaning, category, session['user_id']], fetch_one=True)

        logger.info(f"✓ Dictionary entry added | English: {english_word} | Sanskrit: {sanskrit_word} | By: {session.get('email')}")

        return jsonify({
            'message': 'Dictionary entry added successfully',
            'id': result['id']
        }), 201

    except Exception as e:
        logger.error(f"Add dictionary entry error: {str(e)}")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        return jsonify({'error': 'Failed to add dictionary entry'}), 500

@app.route('/api/dictionary/<int:entry_id>', methods=['PUT'])
@admin_required
def update_dictionary_entry(entry_id):
    """Update dictionary entry (admin only)"""
    try:
        data = request.get_json()
        english_word = data.get('english_word', '').strip().lower()
        sanskrit_word = data.get('sanskrit_word', '').strip()
        transliteration = data.get('transliteration', '').strip()
        meaning = data.get('meaning', '').strip()
        category = data.get('category', 'general').strip()

        if not english_word or not sanskrit_word:
            return jsonify({'error': 'English word and Sanskrit word are required'}), 400

        # Check if entry exists
        existing = execute_query(
            'SELECT id FROM sanskrit_dictionary WHERE id = %s',
            [entry_id],
            fetch_one=True
        )

        if not existing:
            return jsonify({'error': 'Dictionary entry not found'}), 404

        # Update entry
        execute_query('''
            UPDATE sanskrit_dictionary
            SET english_word = %s, sanskrit_word = %s, transliteration = %s,
                meaning = %s, category = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        ''', [english_word, sanskrit_word, transliteration, meaning, category, entry_id])

        logger.info(f"✓ Dictionary entry updated | ID: {entry_id} | English: {english_word} | By: {session.get('email')}")

        return jsonify({'message': 'Dictionary entry updated successfully'})

    except Exception as e:
        logger.error(f"Update dictionary entry error: {str(e)}")
        return jsonify({'error': 'Failed to update dictionary entry'}), 500

@app.route('/api/dictionary/<int:entry_id>', methods=['DELETE'])
@admin_required
def delete_dictionary_entry(entry_id):
    """Delete dictionary entry (admin only)"""
    try:
        # Check if entry exists
        existing = execute_query(
            'SELECT english_word FROM sanskrit_dictionary WHERE id = %s',
            [entry_id],
            fetch_one=True
        )

        if not existing:
            return jsonify({'error': 'Dictionary entry not found'}), 404

        # Delete entry
        execute_query('DELETE FROM sanskrit_dictionary WHERE id = %s', [entry_id])

        logger.info(f"✓ Dictionary entry deleted | ID: {entry_id} | Word: {existing['english_word']} | By: {session.get('email')}")

        return jsonify({'message': 'Dictionary entry deleted successfully'})

    except Exception as e:
        logger.error(f"Delete dictionary entry error: {str(e)}")
        return jsonify({'error': 'Failed to delete dictionary entry'}), 500

@app.route('/api/dictionary/categories', methods=['GET'])
@login_required
def get_dictionary_categories():
    """Get list of all categories"""
    try:
        categories = execute_query('''
            SELECT DISTINCT category
            FROM sanskrit_dictionary
            WHERE category IS NOT NULL
            ORDER BY category
        ''')

        category_list = [cat['category'] for cat in categories] if categories else []

        return jsonify({'categories': category_list})

    except Exception as e:
        logger.error(f"Get categories error: {str(e)}")
        return jsonify({'error': 'Failed to fetch categories'}), 500

# ============= Feature Settings Routes (Admin Control) =============

@app.route('/api/settings/features', methods=['GET'])
@login_required
def get_feature_settings():
    """Get all feature settings (accessible to all logged-in users)"""
    try:
        settings = execute_query('''
            SELECT feature_name, enabled
            FROM feature_settings
        ''', fetch_all=True)

        # Convert to dict for easy frontend access
        settings_dict = {s['feature_name']: s['enabled'] for s in (settings or [])}

        return jsonify({'features': settings_dict})

    except Exception as e:
        logger.error(f"Get feature settings error: {str(e)}")
        return jsonify({'error': 'Failed to fetch settings'}), 500

@app.route('/api/settings/features/<feature_name>', methods=['PUT'])
@admin_required
def update_feature_setting(feature_name):
    """Update a feature setting (admin only)"""
    try:
        data = request.get_json()
        enabled = data.get('enabled', True)

        # Validate boolean
        if not isinstance(enabled, bool):
            return jsonify({'error': 'enabled must be a boolean'}), 400

        # Check if setting exists
        existing = execute_query(
            'SELECT id FROM feature_settings WHERE feature_name = %s',
            [feature_name],
            fetch_one=True
        )

        if not existing:
            return jsonify({'error': 'Feature setting not found'}), 404

        # Update setting
        execute_query('''
            UPDATE feature_settings
            SET enabled = %s, updated_by = %s, updated_at = CURRENT_TIMESTAMP
            WHERE feature_name = %s
        ''', [enabled, session['user_id'], feature_name])

        logger.info(f"✓ Feature setting updated | Feature: {feature_name} | Enabled: {enabled} | By: {session.get('email')}")

        return jsonify({
            'message': 'Feature setting updated successfully',
            'feature_name': feature_name,
            'enabled': enabled
        })

    except Exception as e:
        logger.error(f"Update feature setting error: {str(e)}")
        return jsonify({'error': 'Failed to update feature setting'}), 500

# ============= Main Routes =============

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    init_database()
    
    app.run(debug=True, port=8000)
