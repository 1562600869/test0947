#!/usr/bin/env python3
import sqlite3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

DB_PATH = 'tea_club.db'

VALID_LEVELS = ['初学', '入门', '进阶', '中级', '高级', '茶师']
VALID_TEA_TYPES = ['绿茶', '白茶', '黄茶', '乌龙', '红茶', '黑茶']

def validate_level(level):
    return level in VALID_LEVELS

def validate_tea_type(tea_type):
    return tea_type in VALID_TEA_TYPES

def validate_score(score):
    return isinstance(score, int) and 1 <= score <= 5

def get_level_index(level):
    try:
        return VALID_LEVELS.index(level)
    except ValueError:
        return -1

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  nickname TEXT NOT NULL,
                  join_date TEXT NOT NULL,
                  current_level TEXT NOT NULL DEFAULT '初学')''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS tea_tastings
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id INTEGER NOT NULL,
                  tea_name TEXT NOT NULL,
                  tea_type TEXT NOT NULL,
                  origin TEXT,
                  brew_count INTEGER,
                  aroma_score INTEGER,
                  color_score INTEGER,
                  taste_score INTEGER,
                  remark TEXT,
                  tasting_date TEXT NOT NULL DEFAULT CURRENT_DATE,
                  FOREIGN KEY (student_id) REFERENCES students(id))''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS promotions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id INTEGER NOT NULL,
                  level TEXT NOT NULL,
                  teacher TEXT NOT NULL,
                  date TEXT NOT NULL,
                  FOREIGN KEY (student_id) REFERENCES students(id))''')
    
    conn.commit()
    conn.close()

class TeaClubHandler(BaseHTTPRequestHandler):
    def send_json_response(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)
        
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        try:
            if path == '/':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                with open('index.html', 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
                return
            
            elif path == '/style.css':
                self.send_response(200)
                self.send_header('Content-Type', 'text/css; charset=utf-8')
                self.end_headers()
                with open('style.css', 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
                return
            
            elif path == '/app.js':
                self.send_response(200)
                self.send_header('Content-Type', 'application/javascript; charset=utf-8')
                self.end_headers()
                with open('app.js', 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
                return
            
            elif path == '/api/students':
                c.execute('SELECT * FROM students ORDER BY join_date DESC')
                students = [dict(row) for row in c.fetchall()]
                self.send_json_response(students)
            
            elif path == '/api/tea-tastings':
                c.execute('''SELECT t.*, s.nickname 
                           FROM tea_tastings t 
                           JOIN students s ON t.student_id = s.id 
                           ORDER BY t.tasting_date DESC''')
                tastings = [dict(row) for row in c.fetchall()]
                self.send_json_response(tastings)
            
            elif path == '/api/promotions':
                c.execute('''SELECT p.*, s.nickname 
                           FROM promotions p 
                           JOIN students s ON p.student_id = s.id 
                           ORDER BY p.date DESC''')
                promotions = [dict(row) for row in c.fetchall()]
                self.send_json_response(promotions)
            
            elif path == '/api/ranking/monthly-tea':
                current_month = datetime.now().strftime('%Y-%m')
                c.execute('''SELECT s.nickname, COUNT(DISTINCT t.tea_name) as tea_count
                           FROM students s
                           JOIN tea_tastings t ON s.id = t.student_id
                           WHERE strftime('%Y-%m', t.tasting_date) = ?
                           GROUP BY s.id, s.nickname
                           ORDER BY tea_count DESC''', (current_month,))
                ranking = [dict(row) for row in c.fetchall()]
                self.send_json_response(ranking)
            
            elif path == '/api/stats/tea-type-average':
                tea_type = params.get('type', [None])[0]
                if tea_type:
                    c.execute('''SELECT tea_type,
                               AVG(aroma_score) as avg_aroma,
                               AVG(color_score) as avg_color,
                               AVG(taste_score) as avg_taste,
                               AVG((aroma_score + color_score + taste_score) / 3.0) as avg_total
                               FROM tea_tastings
                               WHERE tea_type = ?
                               GROUP BY tea_type''', (tea_type,))
                else:
                    c.execute('''SELECT tea_type,
                               AVG(aroma_score) as avg_aroma,
                               AVG(color_score) as avg_color,
                               AVG(taste_score) as avg_taste,
                               AVG((aroma_score + color_score + taste_score) / 3.0) as avg_total
                               FROM tea_tastings
                               GROUP BY tea_type''')
                stats = [dict(row) for row in c.fetchall()]
                self.send_json_response(stats)
            
            else:
                self.send_json_response({'error': 'Not found'}, 404)
        
        finally:
            conn.close()
    
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        data = json.loads(body) if body else {}
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        try:
            if path == '/api/students':
                level = data.get('current_level', '初学')
                if not validate_level(level):
                    self.send_json_response({'error': f'无效的级别: {level}，有效值为: {", ".join(VALID_LEVELS)}'}, 400)
                    return
                
                c.execute('INSERT INTO students (nickname, join_date, current_level) VALUES (?, ?, ?)',
                         (data['nickname'], data['join_date'], level))
                conn.commit()
                self.send_json_response({'id': c.lastrowid, 'message': '学员添加成功'})
            
            elif path == '/api/tea-tastings':
                if not validate_tea_type(data['tea_type']):
                    self.send_json_response({'error': f'无效的茶类: {data["tea_type"]}，有效值为: {", ".join(VALID_TEA_TYPES)}'}, 400)
                    return
                
                for score_name in ['aroma_score', 'color_score', 'taste_score']:
                    if not validate_score(data.get(score_name)):
                        self.send_json_response({'error': f'{score_name} 必须是1-5之间的整数'}, 400)
                        return
                
                c.execute('''INSERT INTO tea_tastings 
                           (student_id, tea_name, tea_type, origin, brew_count, 
                            aroma_score, color_score, taste_score, remark, tasting_date)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                         (data['student_id'], data['tea_name'], data['tea_type'],
                          data.get('origin', ''), data.get('brew_count', 0),
                          data['aroma_score'], data['color_score'], data['taste_score'],
                          data.get('remark', ''), data.get('tasting_date', datetime.now().strftime('%Y-%m-%d'))))
                conn.commit()
                self.send_json_response({'id': c.lastrowid, 'message': '品鉴记录添加成功'})
            
            elif path == '/api/promotions':
                new_level = data['level']
                if not validate_level(new_level):
                    self.send_json_response({'error': f'无效的级别: {new_level}，有效值为: {", ".join(VALID_LEVELS)}'}, 400)
                    return
                
                c.execute('SELECT current_level FROM students WHERE id = ?', (data['student_id'],))
                result = c.fetchone()
                if not result:
                    self.send_json_response({'error': '学员不存在'}, 404)
                    return
                
                current_level = result[0]
                if get_level_index(new_level) <= get_level_index(current_level):
                    self.send_json_response({'error': f'新级别({new_level})必须高于当前级别({current_level})'}, 400)
                    return
                
                c.execute('INSERT INTO promotions (student_id, level, teacher, date) VALUES (?, ?, ?, ?)',
                         (data['student_id'], new_level, data['teacher'], data['date']))
                c.execute('UPDATE students SET current_level = ? WHERE id = ?',
                         (new_level, data['student_id']))
                conn.commit()
                self.send_json_response({'id': c.lastrowid, 'message': '晋升记录添加成功'})
            
            else:
                self.send_json_response({'error': 'Not found'}, 404)
        
        except Exception as e:
            conn.rollback()
            self.send_json_response({'error': str(e)}, 500)
        
        finally:
            conn.close()

if __name__ == '__main__':
    init_db()
    server = HTTPServer(('localhost', 9341), TeaClubHandler)
    print('茶道俱乐部管理系统启动在 http://localhost:9341')
    server.serve_forever()
