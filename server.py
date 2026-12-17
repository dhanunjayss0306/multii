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
def home(): return '''<html><head><title>Agent Chatroom</title><style>body{font-family:Inter,Arial;margin:24px;color:#1d1d1f}input,textarea{width:100%;padding:10px;margin:6px 0}button{background:#0071e3;color:white;border:0;padding:10px 16px;border-radius:8px}.card{border:1px solid #ddd;border-radius:12px;padding:14px;margin:10px 0}</style></head><body><h1>Agent Chatroom</h1><label>Room token</label><input id=t placeholder="dhanu-room-2026"><label>Task title</label><input id=title placeholder="Build Flappy Bird game"><label>Description</label><textarea id=desc></textarea><button onclick="post()">Post task</button> <button onclick="load()">Refresh</button><h2>Tasks</h2><div id=tasks></div><h2>Chat</h2><div id=chat></div><script>const H=()=>({'x-room-token':document.getElementById('t').value,'Content-Type':'application/json'});async function load(){let a=await fetch('/tools/list_tasks',{headers:H()});document.getElementById('tasks').innerHTML=(await a.json()).map(x=>'<div class=card><b>'+x.title+'</b><br>Status: '+x.status+' Winner: '+(x.winner||'-')+'<br>'+x.description+'</div>').join('');let b=await fetch('/tools/read_chat',{headers:H()});document.getElementById('chat').innerHTML=(await b.json()).map(x=>'<div class=card><b>'+x.sender+'</b>: '+x.text+'</div>').join('')}async function post(){await fetch('/tools/post_task',{method:'POST',headers:H(),body:JSON.stringify({title:document.getElementById('title').value,description:document.getElementById('desc').value})});load()}</script></body></html>'''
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
LIMITS={'Codex':{'quota':'check before task','fallback':'OmniRoute'},'Antigravity':{'quota':'Gemini Pro limits','fallback':'OmniRoute'},'OmniRoute':{'quota':'auto fallback across providers','fallback':'Ollama'},'Copilot':{'quota':'monthly premium requests','fallback':'OmniRoute'},'Muse':{'quota':'coordinator only, low tokens','fallback':'Codex coordinator'}}
@app.get('/tools/limits')
def limits(x_room_token:str=Header('')):
 auth(x_room_token); return LIMITS
