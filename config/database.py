"""
Database module for SQLite operations
"""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from config.settings import SQLITE_DB_PATH

class Database:
    """SQLite database manager for interview records"""
    
    def __init__(self, db_path: str = SQLITE_DB_PATH):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_db(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Interviews table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT,
                email TEXT,
                resume_path TEXT,
                resume_text TEXT,
                interview_template_id INTEGER,
                interview_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'in_progress',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (interview_template_id) REFERENCES interview_templates(id)
            )
        ''')
        
        # Answers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interview_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                question_order INTEGER,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (interview_id) REFERENCES interviews(id)
            )
        ''')
        
        # Interview templates table (admin-created)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS interview_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_name TEXT NOT NULL,
                role_title TEXT,
                description TEXT,
                questions TEXT,
                level TEXT DEFAULT 'junior',
                created_by TEXT,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Resumes table (for storing uploaded resumes)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                candidate_name TEXT,
                candidate_email TEXT,
                extracted_text TEXT,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_interview(
        self,
        candidate_name: str,
        email: str = "",
        notes: str = "",
        resume_path: str = "",
        resume_text: str = "",
        interview_template_id: Optional[int] = None,
    ) -> int:
        """Create a new interview record"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO interviews (
                candidate_name,
                email,
                resume_path,
                resume_text,
                interview_template_id,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (candidate_name, email, resume_path, resume_text, interview_template_id, notes))
        
        conn.commit()
        interview_id = cursor.lastrowid
        conn.close()
        
        return interview_id
    
    def add_answer(self, interview_id: int, question: str, answer: str, question_order: int = None) -> int:
        """Add an answer to an interview"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO answers (interview_id, question, answer, question_order)
            VALUES (?, ?, ?, ?)
        ''', (interview_id, question, answer, question_order))
        
        conn.commit()
        answer_id = cursor.lastrowid
        conn.close()
        
        return answer_id
    
    def create_resume(self, file_name: str, file_path: str, file_size: int, 
                      candidate_name: str = "", candidate_email: str = "", 
                      extracted_text: str = "") -> int:
        """Store resume information"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO resumes (file_name, file_path, file_size, candidate_name, candidate_email, extracted_text)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (file_name, file_path, file_size, candidate_name, candidate_email, extracted_text))
        
        conn.commit()
        resume_id = cursor.lastrowid
        conn.close()
        
        return resume_id
    
    def create_interview_template(self, template_name: str, role_title: str, 
                                 questions: str, level: str = "junior", 
                                 description: str = "", created_by: str = "") -> int:
        """Create an interview template (admin)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO interview_templates (template_name, role_title, description, questions, level, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (template_name, role_title, description, questions, level, created_by))
        
        conn.commit()
        template_id = cursor.lastrowid
        conn.close()
        
        return template_id
    
    def get_interview_template(self, template_id: int) -> Optional[Dict[str, Any]]:
        """Get interview template details"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM interview_templates WHERE id = ?', (template_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def list_interview_templates(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """List available interview templates"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute('SELECT * FROM interview_templates WHERE is_active = 1 ORDER BY created_at DESC')
        else:
            cursor.execute('SELECT * FROM interview_templates ORDER BY created_at DESC')
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_resume(self, resume_id: int) -> Optional[Dict[str, Any]]:
        """Get resume information"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM resumes WHERE id = ?', (resume_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def list_resumes(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List uploaded resumes"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM resumes ORDER BY upload_date DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_interview(self, interview_id: int) -> Optional[Dict[str, Any]]:
        """Get interview details"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM interviews WHERE id = ?', (interview_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def get_interview_answers(self, interview_id: int) -> List[Dict[str, Any]]:
        """Get all answers for an interview"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM answers WHERE interview_id = ? ORDER BY question_order', (interview_id,))
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def update_interview_status(self, interview_id: int, status: str):
        """Update interview status"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE interviews 
            SET status = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (status, interview_id))
        
        conn.commit()
        conn.close()
    
    def list_interviews(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent interviews"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM interviews ORDER BY created_at DESC LIMIT ?', (limit,))
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def close(self):
        """Close database connection"""
        pass


# Global database instance
_db_instance: Optional[Database] = None

def get_db() -> Database:
    """Get or create database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
