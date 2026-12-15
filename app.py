from __future__ import annotations
import os, sqlite3
from datetime import date
from functools import wraps
from pathlib import Path
import requests
from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

ROOT=Path(__file__).resolve().parent
DB_PATH=Path(os.environ.get('NOOR_DB', ROOT/'noor.db'))
app=Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('NOOR_SECRET','change-this-development-key'),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
SOURCE_NOTE='Учебный материал для знакомства. Перед публикацией тексты и ханафитские положения необходимо проверить у местного знающего специалиста.'
SOURCES=[('Коран (переводы смыслов)','https://quran.com/'),('Sunnah.com — сборники хадисов','https://sunnah.com/'),('IslamQA — справочные ответы; сверяйте с местным учёным','https://islamqa.info/'),('AlAdhan — Prayer Times API','https://aladhan.com/prayer-times-api')]
LESSONS=[
('islam','Что такое Ислам','Ислам — вера в единого Бога и стремление жить в покорности Ему, совершая добро и избегая несправедливости.','https://quran.com/3/19'),
('allah','Кто такой Аллах','Аллах — арабское имя Единого Бога, Творца и Господа всего сущего. Ислам учит поклоняться только Ему.','https://quran.com/112'),
('muhammad','Пророк Мухаммад ﷺ','Мухаммад ﷺ — последний посланник Бога в исламской вере. Мусульмане уважают его и изучают его пример по надёжным источникам.','https://quran.com/33/40'),
('pillars-islam','Пять столпов Ислама','Свидетельство веры, пять ежедневных молитв, обязательная милостыня при соблюдении условий, пост Рамадана и паломничество при возможности.','https://sunnah.com/bukhari:8'),
('iman','Шесть основ имана','Вера в Аллаха, ангелов, Писания, посланников, Последний день и предопределение. Подробности изучайте с наставником.','https://sunnah.com/muslim:8a'),
('quran','Что такое Коран','Коран — священное Писание ислама, ниспосланное пророку Мухаммаду ﷺ. Переводы передают смысл и не заменяют арабский текст.','https://quran.com/'),
('sunnah','Что такое сунна','Сунна — переданный пример пророка ﷺ: его слова, действия и одобрения. Сообщения о сунне проверяют по достоверности и контексту.','https://sunnah.com/'),
('halal','Халяль и харам','Халяль — дозволенное, харам — запрещённое религиозными нормами. В сложных вопросах обращайтесь к квалифицированному специалисту.','https://quran.com/16/116'),
('akhlaq','Исламское поведение','Доброта, честность, справедливость, забота о родителях и соседях — важные нравственные ориентиры.','https://quran.com/16/90')]
WUDU=[('Подготовка и намерение','Убедитесь, что вода чистая и доступна. Намерение относится к сердцу; особая произносимая формула не приводится.'),('Вымойте кисти рук','Омойте обе кисти. Число повторов и статус отдельных действий уточняйте по выбранному мазхабу.'),('Прополощите рот','Наберите немного воды и прополощите рот, не причиняя себе вреда.'),('Промойте нос','Осторожно втяните немного воды в нос и очистите его. При болезни действуйте безопасно.'),('Вымойте лицо','Омойте лицо полностью, от линии роста волос до подбородка и от одной стороны до другой.'),('Вымойте руки до локтей','Омойте правую, затем левую руку, включая локти; проверьте, что вода достигла всей поверхности.'),('Протрите голову','Влажными руками протрите голову. Точный объём протирания зависит от правовой школы.'),('Вымойте ноги','Омойте правую, затем левую ногу до щиколоток, включая участки между пальцами.'),('Завершение','Проверьте, не осталось ли сухих мест. Не приписывайте омовению формулы без проверки источника.')]
PRAYER=[('Перед молитвой','Проверьте время, чистоту тела и одежды, место, покрытие аурата и направление киблы. Для практики обратитесь к учителю.'),('Намерение и вступление','Определите в сердце, какую молитву совершаете. Произносимые формулы изучайте у квалифицированного наставника.'),('Стояние (кыям)','Если здоровье позволяет, молящийся стоит и читает установленные тексты. Здесь не приводятся непроверенные транслитерации.'),('Поясной поклон (руку)','Совершите поясной поклон согласно обучению выбранной школы. Попросите наставника проверить положение тела.'),('Выпрямление и земной поклон','Выпрямитесь, затем выполните земной поклон и сядьте между поклонами в последовательности, показанной учителем.'),('Завершение молитвы','Число ракаатов и порядок зависят от вида молитвы. Завершите её по проверенному руководству.')]
ARABIC=list(zip('ا ب ت ث ج ح خ د ذ ر ز س ش ص ض ط ظ ع غ ف ق ك ل م ن ه و ي'.split(),'алиф ба та са джим ха ха даль заль ра зай син шин сад дад та за айн гайн фа каф каф лям мим нун ха вав йа'.split()))
DUAS=[('Аят аль-Курси (2:255)','اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ','Начало аята для ориентира; полный арабский текст и перевод — по ссылке.','https://quran.com/2/255','Аят Корана'),('Сура Аль-Фатиха (1)','بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ','Начало суры; полный текст и перевод — по ссылке.','https://quran.com/1','Сура'),('Сура Аль-Ихляс (112)','قُلْ هُوَ اللَّهُ أَحَدٌ','Начало суры; полный текст и перевод — по ссылке.','https://quran.com/112','Сура'),('Мольба при входе в мечеть','','Текст не приводим по памяти. Сверьте арабский текст, перевод и контекст по источнику.','https://sunnah.com/search?q=entering+mosque','Дуа — подборка')]

def get_db():
 if 'db' not in g:
  DB_PATH.parent.mkdir(parents=True,exist_ok=True); g.db=sqlite3.connect(DB_PATH); g.db.row_factory=sqlite3.Row
 return g.db
@app.teardown_appcontext
def close_db(_e=None):
 c=g.pop('db',None)
 if c: c.close()
def init_db():
 with sqlite3.connect(DB_PATH) as c:
  c.executescript('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,language TEXT DEFAULT "ru"); CREATE TABLE IF NOT EXISTS progress(user_id INTEGER NOT NULL,lesson_id TEXT NOT NULL,completed_at TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(user_id,lesson_id),FOREIGN KEY(user_id) REFERENCES users(id)); CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,score INTEGER NOT NULL,total INTEGER NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(user_id) REFERENCES users(id));')
init_db()
def current_user():
 return get_db().execute('SELECT * FROM users WHERE id=?',(session['user_id'],)).fetchone() if session.get('user_id') else None
@app.context_processor
def globals_template(): return {'current_user':current_user(),'lang':session.get('lang','ru'),'source_note':SOURCE_NOTE,'theme':session.get('theme','dark')}
def login_required(fn):
 @wraps(fn)
 def wrapped(*a,**kw):
  if not current_user(): flash('Войдите, чтобы сохранять прогресс.','info'); return redirect(url_for('login',next=request.path))
  return fn(*a,**kw)
 return wrapped
@app.get('/')
def home():
 done=get_db().execute('SELECT COUNT(*) FROM progress WHERE user_id=?',(current_user()['id'],)).fetchone()[0] if current_user() else 0
 return render_template('home.html',lessons=LESSONS[:4],done=done,total=len(LESSONS)+len(WUDU)+len(PRAYER))
@app.route('/register',methods=['GET','POST'])
def register():
 if request.method=='GET': return render_template('auth.html',mode='register')
 name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
 if len(name)<2 or '@' not in email or len(password)<8: flash('Укажите имя, корректную почту и пароль от 8 символов.','error'); return redirect(url_for('register'))
 try:
  cur=get_db().execute('INSERT INTO users(name,email,password) VALUES(?,?,?)',(name,email,generate_password_hash(password))); get_db().commit(); session['user_id']=cur.lastrowid; flash('Аккаунт создан.','success'); return redirect(url_for('home'))
 except sqlite3.IntegrityError: flash('Эта почта уже зарегистрирована.','error'); return redirect(url_for('register'))
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='GET': return render_template('auth.html',mode='login')
 row=get_db().execute('SELECT * FROM users WHERE email=?',(request.form.get('email','').strip().lower(),)).fetchone()
 if not row or not check_password_hash(row['password'],request.form.get('password','')): flash('Почта или пароль не подошли.','error'); return redirect(url_for('login'))
 session.clear(); session['user_id']=row['id']; return redirect(request.args.get('next') or url_for('home'))
@app.post('/logout')
def logout(): session.clear(); return redirect(url_for('home'))
@app.post('/language')
def language(): session['lang']=request.form.get('language') if request.form.get('language') in ('ru','ky') else 'ru'; return redirect(request.referrer or url_for('home'))
@app.post('/theme')
def theme(): session['theme']='light' if request.form.get('theme')=='light' else 'dark'; return redirect(request.referrer or url_for('home'))
@app.get('/basics')
def basics(): return render_template('basics.html',lessons=LESSONS)
@app.get('/learn/<section>')
def learn(section):
 steps=WUDU if section=='wudu' else PRAYER if section=='prayer' else None
 if steps is None: return render_template('404.html'),404
 i=max(0,min(len(steps)-1,request.args.get('step',0,type=int)))
 return render_template('steps.html',section=section,steps=steps,index=i,title='Омовение — тахарат' if section=='wudu' else 'Учимся совершать намаз')
@app.post('/progress/<lesson_id>')
def save_progress(lesson_id):
 if not current_user(): return jsonify(error='login_required'),401
 valid={x[0] for x in LESSONS}|{f'wudu-{i}' for i in range(len(WUDU))}|{f'prayer-{i}' for i in range(len(PRAYER))}
 if lesson_id in valid: get_db().execute('INSERT OR IGNORE INTO progress(user_id,lesson_id) VALUES(?,?)',(current_user()['id'],lesson_id)); get_db().commit()
 return jsonify(ok=True)
@app.get('/alphabet')
def alphabet(): return render_template('alphabet.html',letters=ARABIC)
@app.post('/api/quiz')
def quiz():
 answers=request.get_json(silent=True) or {}; correct=dict(zip('ا ب ت ث ج'.split(),'алиф ба та са джим'.split())); score=sum(correct.get(k)==v for k,v in answers.items())
 if current_user(): get_db().execute('INSERT INTO quiz_results(user_id,score,total) VALUES(?,?,?)',(current_user()['id'],score,len(answers))); get_db().commit()
 return jsonify(score=score,total=len(answers),message=f'Правильных ответов: {score} из {len(answers)}')
@app.get('/library')
def library(): return render_template('library.html',duas=DUAS,sources=SOURCES)
@app.get('/search')
def search():
 q=request.args.get('q','').strip().lower(); results=[]
 for slug,title,body,src in LESSONS:
  if q and q in (title+' '+body).lower(): results.append({'title':title,'body':body,'url':url_for('basics')+'#'+slug})
 for title,body,sec in [('Омовение — тахарат','Пошаговый урок омовения','wudu'),('Учимся совершать намаз','Пошаговый урок молитвы','prayer')]:
  if q and q in (title+body).lower(): results.append({'title':title,'body':body,'url':url_for('learn',section=sec)})
 return render_template('search.html',q=q,results=results)
@app.get('/progress')
@login_required
def progress_page():
 u=current_user()['id']; return render_template('progress.html',completed=get_db().execute('SELECT lesson_id,completed_at FROM progress WHERE user_id=? ORDER BY completed_at DESC',(u,)).fetchall(),quizzes=get_db().execute('SELECT score,total,created_at FROM quiz_results WHERE user_id=? ORDER BY id DESC LIMIT 10',(u,)).fetchall())
@app.get('/prayer-times')
def prayer_times(): return render_template('prayer_times.html')
@app.get('/api/prayer-times')
def prayer_api():
 city=request.args.get('city','').strip(); country=request.args.get('country','').strip(); method=request.args.get('method','3'); school=request.args.get('school','1'); day=request.args.get('date',date.today().strftime('%d-%m-%Y'))
 if not city or not country: return jsonify(error='Введите город и страну.'),400
 if not method.isdigit() or not school.isdigit(): return jsonify(error='Некорректный метод расчёта или мазхаб.'),400
 try:
  r=requests.get('https://api.aladhan.com/v1/timingsByCity/'+day,params={'city':city,'country':country,'method':method,'school':school},timeout=12); r.raise_for_status(); d=r.json()
  if d.get('code')!=200: return jsonify(error='Источник не вернул расписание.'),502
  data=d['data']; return jsonify(date=data['date']['readable'],hijri=data['date']['hijri']['date'],timezone=data['meta'].get('timezone'),method=data['meta'].get('method',{}).get('name'),school='Ханафитский (Asr 2)' if school=='1' else 'Шафиитский (Asr 1)',timings={k:data['timings'][k] for k in ['Fajr','Sunrise','Dhuhr','Asr','Maghrib','Isha']})
 except requests.RequestException: return jsonify(error='Не удалось получить ответ API. Проверьте соединение и попробуйте снова.'),502
@app.errorhandler(404)
def missing(_): return render_template('404.html'),404
if __name__=='__main__': app.run(debug=os.environ.get('NOOR_DEBUG')=='1',host='127.0.0.1',port=int(os.environ.get('PORT',5000)))
