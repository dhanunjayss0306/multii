from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import sqlite3, os, time, uuid
DB=os.path.join(os.path.dirname(__file__),'chatroom.db'); TOKEN=os.getenv('ROOM_TOKEN','dev-token')
app=FastAPI(title='Agent Chatroom MCP')
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 c.executescript('''CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,title TEXT,description TEXT,status TEXT,winner TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS bids(id TEXT PRIMARY KEY,task_id TEXT,agent TEXT,plan TEXT,confidence INT,minutes INT,created REAL);
 CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,room TEXT,sender TEXT,text TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY,task_id TEXT,agent TEXT,text TEXT,created REAL);
 CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY,task_id TEXT,agent TEXT,text TEXT,score INT,created REAL);'''); return c
def auth(t):
 if t!=TOKEN: raise HTTPException(401,'bad room token')
class Task(BaseModel): title:str; description:str=''
class Bid(BaseModel): agent:str; plan:str; confidence:int=50; minutes:int=30
class Msg(BaseModel): sender:str; text:str; room:str='main'
class Result(BaseModel): agent:str; text:str
class Review(BaseModel): agent:str; text:str; score:int=5
@app.get('/',response_class=HTMLResponse)
def home(): return '<h1>Agent Chatroom</h1><p>MCP tools: post_task, bid_task, claim_task, submit_result, review_result, send_message, read_chat</p><p>API docs: /docs</p>'
@app.post('/tools/post_task')
def post_task(x:Task,x_room_token:str=Header('')):
 auth(x_room_token); i=str(uuid.uuid4())[:8]; c=db(); c.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?)',(i,x.title,x.description,'open','',time.time())); c.commit(); return {'task_id':i,'status':'open'}
@app.get('/tools/list_tasks')
def list_tasks(x_room_token:str=Header('')):
 auth(x_room_token); return [dict(r) for r in db().execute('SELECT * FROM tasks ORDER BY created DESC')]
@app.post('/tools/bid_task/{task_id}')
def bid(task_id:str,x:Bid,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute('INSERT INTO bids VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4())[:8],task_id,x.agent,x.plan,x.confidence,x.minutes,time.time())); c.commit(); return {'ok':True}
@app.get('/tools/bids/{task_id}')
def bids(task_id:str,x_room_token:str=Header('')):
 auth(x_room_token); return [dict(r) for r in db().execute('SELECT * FROM bids WHERE task_id=? ORDER BY confidence DESC,minutes ASC',(task_id,))]
@app.post('/tools/claim_task/{task_id}')
def claim(task_id:str,x:Result,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute("UPDATE tasks SET status='claimed',winner=? WHERE id=?",(x.agent,task_id)); c.commit(); return {'task_id':task_id,'winner':x.agent}
@app.post('/tools/submit_result/{task_id}')
def result(task_id:str,x:Result,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute('INSERT INTO results VALUES(?,?,?,?,?)',(str(uuid.uuid4())[:8],task_id,x.agent,x.text,time.time())); c.execute("UPDATE tasks SET status='review' WHERE id=?",(task_id,)); c.commit(); return {'ok':True,'status':'review'}
@app.post('/tools/review_result/{task_id}')
def review(task_id:str,x:Review,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?)',(str(uuid.uuid4())[:8],task_id,x.agent,x.text,x.score,time.time())); c.commit(); return {'ok':True}
@app.post('/tools/send_message')
def send(x:Msg,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute('INSERT INTO messages VALUES(?,?,?,?,?)',(str(uuid.uuid4())[:8],x.room,x.sender,x.text,time.time())); c.commit(); return {'ok':True}
@app.get('/tools/read_chat')
def read(room:str='main',x_room_token:str=Header('')):
 auth(x_room_token); return [dict(r) for r in db().execute('SELECT * FROM messages WHERE room=? ORDER BY created',(room,))]
STRENGTHS={'Muse':['plan','research','review'],'Codex':['backend','logic','tests'],'Antigravity':['frontend','ui','game','browser'],'OmniRoute':['coding','docs','review'],'Ollama':['small','summary']}
@app.get('/tools/strengths')
def strengths(x_room_token:str=Header('')):
 auth(x_room_token); return STRENGTHS
@app.post('/tools/assign_task/{task_id}')
def assign(task_id:str,x:Result,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); c.execute("UPDATE tasks SET status='assigned',winner=? WHERE id=?",(x.agent,task_id)); c.execute('INSERT INTO messages VALUES(?,?,?,?,?)',(str(uuid.uuid4())[:8],'main','Coordinator',f'{x.agent}, you do task {task_id}. {x.text}',time.time())); c.commit(); return {'task_id':task_id,'assigned_to':x.agent}
@app.post('/tools/challenge_task/{task_id}')
def challenge(task_id:str,x:Bid,x_room_token:str=Header('')):
 auth(x_room_token); c=db(); existing=c.execute('SELECT COUNT(*) FROM bids WHERE task_id=? AND agent=?',(task_id,x.agent)).fetchone()[0]
 if existing: raise HTTPException(409,'one challenge max per agent')
 c.execute('INSERT INTO bids VALUES(?,?,?,?,?,?,?)',(str(uuid.uuid4())[:8],task_id,x.agent,x.plan,x.confidence,x.minutes,time.time())); c.commit(); return {'ok':True,'note':'coordinator decides once'}
