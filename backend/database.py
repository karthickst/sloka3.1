"""
Simplified PostgreSQL-only database module for Sloka Course Management System
This module handles all database operations using Vercel PostgreSQL.
"""

import os
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash
import traceback
from backend.logger import logger

def get_connection():
    """Get PostgreSQL connection using Vercel environment variables"""
    try:
        # Vercel provides DATABASE_URL automatically for PostgreSQL
        database_url = os.environ.get('DATABASE_URL')
        
        if not database_url:
            # Fallback to individual components if DATABASE_URL not set
            host = os.environ.get('DB_HOST')
            port = os.environ.get('DB_PORT', '5432')
            database = os.environ.get('DB_NAME') 
            user = os.environ.get('DB_USER')
            password = os.environ.get('DB_PASSWORD')
            
            if not all([host, database, user, password]):
                raise ValueError("Database connection parameters not set. Please configure DATABASE_URL or individual DB_* environment variables.")
            
            database_url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
        
        # Use SSL for production databases (required by Vercel Postgres)
        sslmode = 'require'
        
        conn = psycopg2.connect(
            database_url,
            cursor_factory=RealDictCursor,
            sslmode=sslmode
        )
        
        logger.debug("✅ PostgreSQL connection established")
        return conn
        
    except Exception as e:
        logger.error(f"❌ PostgreSQL connection failed: {str(e)}")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        raise

def init_database():
    """Initialize PostgreSQL database with tables and sample data"""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        logger.info("🔧 Initializing PostgreSQL database...")
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                hashed_password VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL CHECK (role IN ('admin', 'student')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create courses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS courses (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                content_richtext TEXT,
                lyrics TEXT,
                audio TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create course_sections table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS course_sections (
                id SERIAL PRIMARY KEY,
                course_id INTEGER NOT NULL,
                section_number INTEGER NOT NULL,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
                UNIQUE(course_id, section_number)
            )
        ''')

        # Create assigned_courses table (many-to-many relationship)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assigned_courses (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
                UNIQUE(user_id, course_id)
            )
        ''')

        # Create files table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id SERIAL PRIMARY KEY,
                course_id INTEGER NOT NULL,
                section_id INTEGER,
                filename VARCHAR(255) NOT NULL,
                file_path VARCHAR(255) NOT NULL,
                file_type VARCHAR(50),
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
                FOREIGN KEY (section_id) REFERENCES course_sections(id) ON DELETE CASCADE
            )
        ''')

        # Add description column to files table if it doesn't exist
        cursor.execute('''
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='files' AND column_name='description'
                ) THEN
                    ALTER TABLE files ADD COLUMN description TEXT;
                END IF;
            END $$;
        ''')

        # Create server_instance table to track server restarts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS server_instance (
                id SERIAL PRIMARY KEY,
                instance_id VARCHAR(64) UNIQUE NOT NULL,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create sessions table for server-side session tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                session_token VARCHAR(64) UNIQUE NOT NULL,
                instance_id VARCHAR(64) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')

        # Create index for faster session lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_sessions_token
            ON user_sessions(session_token)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_sessions_user
            ON user_sessions(user_id)
        ''')

        # Create Sanskrit dictionary table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sanskrit_dictionary (
                id SERIAL PRIMARY KEY,
                english_word VARCHAR(255) UNIQUE NOT NULL,
                sanskrit_word VARCHAR(255) NOT NULL,
                transliteration VARCHAR(255),
                meaning TEXT,
                category VARCHAR(100),
                added_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (added_by) REFERENCES users(id) ON DELETE SET NULL
            )
        ''')

        # Create index for faster dictionary lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_dict_english
            ON sanskrit_dictionary(english_word)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_dict_category
            ON sanskrit_dictionary(category)
        ''')

        # Create feature settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS feature_settings (
                id SERIAL PRIMARY KEY,
                feature_name VARCHAR(100) UNIQUE NOT NULL,
                enabled BOOLEAN DEFAULT true,
                updated_by INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
            )
        ''')

        # Create index for faster feature lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_feature_name
            ON feature_settings(feature_name)
        ''')

        # Insert default feature settings
        cursor.execute('''
            INSERT INTO feature_settings (feature_name, enabled)
            VALUES ('sanskrit_ai_chat', true)
            ON CONFLICT (feature_name) DO NOTHING
        ''')

        # Generate new server instance ID and clean up old sessions
        import uuid
        instance_id = str(uuid.uuid4())

        # Insert new server instance
        cursor.execute('''
            INSERT INTO server_instance (instance_id, started_at)
            VALUES (%s, CURRENT_TIMESTAMP)
        ''', [instance_id])

        # Delete sessions from previous server instances (invalidate on restart)
        cursor.execute('''
            DELETE FROM user_sessions
            WHERE instance_id != %s OR expires_at < CURRENT_TIMESTAMP
        ''', [instance_id])

        logger.info(f"🔐 New server instance: {instance_id[:8]}...")
        logger.info(f"🧹 Invalidated sessions from previous server instances")

        # Check if sample data already exists
        cursor.execute('SELECT COUNT(*) FROM users')
        user_count = cursor.fetchone()['count']
        
        if user_count == 0:
            logger.info("📦 Creating sample data...")
            
            # Add sample admin and students
            admin_pass = generate_password_hash('admin!123', method='pbkdf2:sha256')
            student1_pass = generate_password_hash('student123', method='pbkdf2:sha256')
            student2_pass = generate_password_hash('student123', method='pbkdf2:sha256')

            cursor.execute('''
                INSERT INTO users (email, hashed_password, role)
                VALUES
                    (%s, %s, 'admin'),
                    (%s, %s, 'student'),
                    (%s, %s, 'student')
            ''', [
                'admin@saikalpataru.com', admin_pass,
                'student1@example.com', student1_pass,
                'student2@example.com', student2_pass
            ])

            # Add sample course
            cursor.execute('''
                INSERT INTO courses (title, description, content_richtext, lyrics)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            ''', [
                'Sample Sloka Course',
                'A sample course to demonstrate the Sloka Course Management System',
                '<h2>Welcome to Sloka Course Management</h2><p>This is a sample course with rich text content.</p>',
                'Sample lyrics content for the course'
            ])
            
            course_result = cursor.fetchone()
            if course_result:
                course_id = course_result['id']
                
                # Assign course to students
                cursor.execute('''
                    INSERT INTO assigned_courses (user_id, course_id)
                    SELECT u.id, %s FROM users u WHERE u.role = 'student'
                ''', [course_id])

            logger.info("✅ Sample data created:")
            logger.info("   👨‍💼 Admin: admin@saikalpataru.com / admin!123")
            logger.info("   👨‍🎓 Student1: student1@example.com / student123")
            logger.info("   👨‍🎓 Student2: student2@example.com / student123")
            logger.info("   📚 Sample course assigned to students")
            
        else:
            logger.info(f"✅ Database already initialized with {user_count} users")

        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info("🎉 PostgreSQL database initialization complete!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {str(e)}")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        if conn:
            conn.rollback()
            conn.close()
        raise

def ensure_tables_exist():
    """Ensure all required database tables exist"""
    return init_database()

def execute_query(query, params=None, fetch_one=False, fetch_all=None):
    """
    Execute a query and return results
    Handles both PostgreSQL cursor-based and direct execution patterns
    Defaults to fetch_all=True for SELECT statements, unless fetch_one=True is specified
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Execute the query
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        # Auto-detect if we should fetch results based on query type
        query_upper = query.strip().upper()
        is_select = query_upper.startswith('SELECT')
        
        # Handle different return types
        if fetch_one:
            result = cursor.fetchone()
        elif fetch_all is True or (fetch_all is None and is_select):
            result = cursor.fetchall()
        else:
            result = None
            
        # Commit for write operations
        if query_upper.startswith(('INSERT', 'UPDATE', 'DELETE', 'CREATE', 'ALTER', 'DROP')):
            conn.commit()
            
        cursor.close()
        conn.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Database query error: {str(e)} | Query: {query[:100]}...")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
        if conn:
            conn.rollback()
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        raise

def get_current_instance_id():
    """Get the current server instance ID"""
    result = execute_query(
        'SELECT instance_id FROM server_instance ORDER BY started_at DESC LIMIT 1',
        fetch_one=True
    )
    return result['instance_id'] if result else None

def create_session(user_id, session_token, session_lifetime_seconds=3600):
    """Create a new session in the database"""
    import uuid
    from datetime import datetime, timedelta

    instance_id = get_current_instance_id()
    if not instance_id:
        raise Exception("No server instance found")

    expires_at = datetime.now() + timedelta(seconds=session_lifetime_seconds)

    execute_query('''
        INSERT INTO user_sessions (user_id, session_token, instance_id, expires_at)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (session_token) DO UPDATE
        SET last_activity = CURRENT_TIMESTAMP,
            expires_at = EXCLUDED.expires_at
    ''', [user_id, session_token, instance_id, expires_at])

    logger.debug(f"Session created for user {user_id}")

def validate_session(session_token):
    """
    Validate a session token against the database
    Returns user_id if valid, None otherwise
    """
    result = execute_query('''
        SELECT s.user_id, s.instance_id, s.expires_at
        FROM user_sessions s
        WHERE s.session_token = %s
        AND s.expires_at > CURRENT_TIMESTAMP
    ''', [session_token], fetch_one=True)

    if not result:
        return None

    # Check if session belongs to current server instance
    current_instance = get_current_instance_id()
    if result['instance_id'] != current_instance:
        logger.debug(f"Session from old server instance, invalidating")
        delete_session(session_token)
        return None

    # Update last activity
    execute_query('''
        UPDATE user_sessions
        SET last_activity = CURRENT_TIMESTAMP
        WHERE session_token = %s
    ''', [session_token])

    return result['user_id']

def delete_session(session_token):
    """Delete a session from the database"""
    execute_query('''
        DELETE FROM user_sessions
        WHERE session_token = %s
    ''', [session_token])
    logger.debug(f"Session deleted")

def cleanup_expired_sessions():
    """Clean up expired sessions (can be called periodically)"""
    execute_query('''
        DELETE FROM user_sessions
        WHERE expires_at < CURRENT_TIMESTAMP
    ''')

if __name__ == '__main__':
    logger.info("🗄️  Database mode: PostgreSQL (Vercel)")
    database_url = os.environ.get('DATABASE_URL', 'Not configured')
    logger.info(f"   Connection: {database_url[:50]}...")

    try:
        init_database()
        logger.info("✅ Database test successful")
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        logger.error(f"Stack trace:\n{traceback.format_exc()}")
