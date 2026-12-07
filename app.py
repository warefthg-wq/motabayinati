
import os, sqlite3, random, secrets, re, base64, io, json, urllib.request, urllib.error, smtplib
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
from email.message import EmailMessage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "motabayinati.db"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(BASE_DIR, "static", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-publishing")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

LESSONS = [
    {"title":"4-1 حل المتباينات بالجمع أو بالطرح","pages":"124–128",
     "summary":"عزل المتغير باستعمال خاصيتي الجمع والطرح، ثم كتابة مجموعة الحل وتمثيلها على خط الأعداد.",
     "body":[
        "المتباينة تقارن بين مقدارين باستعمال إحدى الإشارات: < أو > أو ≤ أو ≥.",
        "خاصية الجمع: إذا أضفنا العدد نفسه إلى طرفي متباينة صحيحة بقيت المتباينة صحيحة، ولا يتغير اتجاه الرمز.",
        "خاصية الطرح: إذا طرحنا العدد نفسه من طرفي متباينة صحيحة بقيت المتباينة صحيحة، ولا يتغير اتجاه الرمز.",
        "لعزل المتغير نستخدم العملية العكسية على الطرفين. مثال: س − 12 ≤ 8، نضيف 12 للطرفين فنحصل على س ≤ 20.",
        "على خط الأعداد: الدائرة المفتوحة للحد غير المشمول (< أو >)، والمغلقة للحد المشمول (≤ أو ≥).",
        "من العبارات اللفظية: أكبر من تعني >، أقل من تعني <، على الأقل تعني ≥، وعلى الأكثر تعني ≤."
     ], "example":"س − 12 ≤ 8  ⟶  س − 12 + 12 ≤ 8 + 12  ⟶  س ≤ 20"},
    {"title":"استكشاف 4-2 معمل الجبر: حل المتباينات","pages":"129",
     "summary":"استعمال بطاقات الجبر لفهم حل المتباينات التي يظهر فيها معامل سالب، ولماذا ينعكس اتجاه الإشارة.",
     "body":[
        "تمثل بطاقات الجبر الحدود الجبرية والأعداد، ويمكن استعمال الأزواج الصفرية لتبسيط طرفي المتباينة.",
        "إذا كان معامل المتغير سالبًا، نضيف بطاقات المتغير الموجبة إلى الطرفين للتخلص من بطاقات المتغير السالبة.",
        "بعد عزل الحد الذي يحتوي المتغير، نقسم على المعامل السالب؛ لذلك نعكس اتجاه إشارة المتباينة.",
        "مثال: −2س ≥ 6. عند القسمة على −2 تنعكس الإشارة، فنحصل على س ≤ −3.",
        "الفكرة الأساسية: لا نعكس الإشارة عند الجمع أو الطرح، وإنما عند الضرب أو القسمة في عدد سالب."
     ], "example":"−2س ≥ 6  ⟶  س ≤ −3"},
    {"title":"4-2 حل المتباينات بالضرب أو بالقسمة","pages":"130–134",
     "summary":"حل المتباينات بالضرب أو القسمة، مع الانتباه إلى إشارة العدد الذي نضرب أو نقسم عليه.",
     "body":[
        "إذا ضربنا طرفي متباينة في عدد موجب أو قسمناهما عليه، يبقى اتجاه إشارة المتباينة كما هو.",
        "إذا ضربنا طرفي متباينة في عدد سالب أو قسمناهما عليه، نعكس اتجاه إشارة المتباينة.",
        "مثال موجب: 3س ≥ 12. نقسم الطرفين على 3 فنحصل على س ≥ 4.",
        "مثال سالب: −2س > 8. نقسم الطرفين على −2 ونعكس > إلى <، فنحصل على س < −4.",
        "بعد الحل، نتحقق بالتعويض بقيمة من مجموعة الحل وقيمة من خارجها. وفي المسائل اللفظية نفسر الناتج وفق سياق المسألة."
     ], "example":"−2س > 8  ⟶  س < −4"},
    {"title":"4-3 حل المتباينات المتعددة الخطوات","pages":"135–139",
     "summary":"تبسيط المتباينة، وفك الأقواس بخاصية التوزيع، وجمع الحدود المتشابهة، ثم عزل المتغير.",
     "body":[
        "نحل المتباينات المتعددة الخطوات بإلغاء أثر العمليات بترتيب مناسب، كما نفعل عند حل المعادلات.",
        "إذا وجدت أقواس، نبدأ بخاصية التوزيع، ثم نجمع الحدود المتشابهة.",
        "نجمع حدود المتغير في طرف والثوابت في الطرف الآخر باستعمال الجمع أو الطرح للطرفين.",
        "إذا انتهينا إلى الضرب أو القسمة في عدد سالب، نعكس اتجاه إشارة المتباينة.",
        "قد ينتج عن الحل عبارة صحيحة دائمًا، فتكون مجموعة الحل جميع الأعداد الحقيقية، أو عبارة غير صحيحة دائمًا، فتكون مجموعة الحل المجموعة الخالية ∅."
     ], "example":"2(س + 3) > 14  ⟶  2س + 6 > 14  ⟶  2س > 8  ⟶  س > 4"},
    {"title":"استكشاف 4-4 معمل الجبر: قراءة العبارات المركبة","pages":"142",
     "summary":"تمييز معنى أداتي الربط (و) و(أو)، وتحديد متى تكون العبارة المركبة صحيحة.",
     "body":[
        "تتكون العبارة المركبة من عبارتين بسيطتين أو أكثر تربط بينهما أداة الربط (و) أو (أو).",
        "تكون العبارة المرتبطة بـ(و) صحيحة فقط إذا كانت العبارتان البسيطتان كلتاهما صحيحتين.",
        "تكون العبارة المرتبطة بـ(أو) صحيحة إذا كانت واحدة على الأقل من العبارتين صحيحة، وقد تكون العبارتان صحيحتين معًا.",
        "مثال: 11 > 5 و 9 > 7 عبارة صحيحة؛ لأن الشرطين صحيحان.",
        "مثال: 11 > 5 و 3 > 7 عبارة غير صحيحة؛ لأن أحد الشرطين غير صحيح."
     ], "example":"(س > 2) و (ص ≤ 5) لا تكون صحيحة إلا إذا تحقق الشرطان معًا."},
    {"title":"4-4 حل المتباينات المركبة","pages":"143–147",
     "summary":"حل متباينات تحتوي (و) أو (أو)، وتمثيل التقاطع والاتحاد على خط الأعداد.",
     "body":[
        "المتباينة المركبة تتكون من متباينتين بسيطتين تربط بينهما (و) أو (أو).",
        "في المتباينة المرتبطة بـ(و)، يجب أن يحقق الحل الشرطين معًا؛ لذلك نأخذ تقاطع مجموعتي الحل.",
        "في المتباينة المرتبطة بـ(أو)، يكفي أن يحقق الحل أحد الشرطين؛ لذلك نأخذ اتحاد مجموعتي الحل.",
        "لحل متباينة مركبة، نحل كل متباينة على حدة، ثم نحدد التقاطع أو الاتحاد وفق أداة الربط.",
        "على خط الأعداد، نستخدم دائرة مفتوحة أو مغلقة بحسب اشتمال الطرف، ثم نظلل الجزء الذي يمثل التقاطع أو الاتحاد.",
        "تذكر: على الأقل تعني ≥، وعلى الأكثر تعني ≤، وبين حدين قد يتطلب استعمال متباينة مزدوجة."
     ], "example":"2 < س و س ≤ 6  ⟶  2 < س ≤ 6"},
    {"title":"4-5 حل المتباينات التي تتضمن القيمة المطلقة","pages":"148–152",
     "summary":"تفسير القيمة المطلقة بوصفها مسافة، وحل المتباينات التي تحتوي على رمز القيمة المطلقة.",
     "body":[
        "القيمة المطلقة للعدد تمثل بعده عن الصفر، ولذلك لا تكون سالبة.",
        "عندما تكون القيمة المطلقة أصغر من عدد موجب، يكون الحل بين حدين ويرتبط غالبًا بأداة (و). مثال: |س| < 4 تعني −4 < س < 4.",
        "عندما تكون القيمة المطلقة أكبر من عدد موجب، يكون الحل خارج الحدين ويرتبط بأداة (أو). مثال: |س| > 4 تعني س < −4 أو س > 4.",
        "إذا كان الحد المقارن سالبًا، فتذكري أن القيمة المطلقة لا تقل عن الصفر؛ لذلك قد تكون المتباينة صحيحة دائمًا أو لا حل لها بحسب رمز المقارنة.",
        "إذا كان داخل القيمة المطلقة تعبير مثل |س − 3|، نأخذ الحالتين: التعبير داخل الرمز غير سالب، أو سالب، ثم نحل كل حالة."
     ], "example":"|س − 3| ≤ 2  ⟶  −2 ≤ س − 3 ≤ 2  ⟶  1 ≤ س ≤ 5"}
]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, avatar TEXT DEFAULT '🦊',
        xp INTEGER DEFAULT 0, email_verified INTEGER DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        question_id TEXT NOT NULL, correct INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, question_id), FOREIGN KEY(user_id) REFERENCES users(id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS email_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        token_hash TEXT NOT NULL UNIQUE, purpose TEXT NOT NULL,
        expires_at INTEGER NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id))""")
    # Migrate existing databases without disturbing existing accounts.
    cols={r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "email_verified" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN email_verified INTEGER DEFAULT 1")
    conn.commit()
    conn.close()

init_db()

def level_for(xp):
    return min(50, xp // 100 + 1)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id") and not session.get("guest"):
            flash("سجّلي الدخول أو اختاري الدخول كضيف للمتابعة.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def account_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("هذه الخاصية تتطلب حسابًا مسجلًا.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def current_user():
    if not session.get("user_id"): return None
    return db().execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

@app.context_processor
def inject_user():
    u = current_user()
    return {"user":u, "level_for":level_for, "is_guest":bool(session.get("guest"))}

def build_questions():
    """Generate 2,100 distinct practice questions aligned to the seven chapter-four sections."""
    qs=[]; used=set(); rng=random.Random(1448)
    levels=[("beginner",2,2),("intermediate",110,110),("advanced",220,220)]
    def add(qid, lesson, prompt, answer, choices, explanation, difficulty):
        if prompt in used: raise ValueError("Duplicate question: "+prompt)
        used.add(prompt)
        opts=list(dict.fromkeys([str(x) for x in choices]))
        if str(answer) not in opts: opts.insert(0,str(answer))
        if len(opts)<2: raise ValueError("Not enough options: "+qid)
        qs.append({"id":qid,"lesson":lesson,"kind":"اختيار من متعدد" if len(opts)>2 else "صح أو خطأ",
                   "prompt":prompt,"answer":str(answer),"choices":opts[:4],
                   "explanation":explanation,"difficulty":difficulty})
    for level,lo,hi in levels:
        for i in range(100):
            a=lo+i; b=lo+100+((i*3+1)%100); c=lo+200+((i*5+2)%100); d=lo+300+((i*7+3)%100)
            # 4-1: addition/subtraction properties (100 per level)
            op=i%4
            if op==0:
                prompt=f"ما حل المتباينة س + {b} > {a+b}؟"; ans=f"س > {a}"
            elif op==1:
                prompt=f"ما حل المتباينة س − {b} ≤ {a}؟"; ans=f"س ≤ {a+b}"
            elif op==2:
                prompt=f"ما حل المتباينة {a} < س − {b}؟"; ans=f"س > {a+b}"
            else:
                prompt=f"ما حل المتباينة {a+b} ≥ س + {b}؟"; ans=f"س ≤ {a}"
            add(f"add-{level}-{i}",0,prompt,ans,[ans,f"س < {a}",f"س ≥ {a+b}",f"س > {a+b+1}"],"نجري عملية الجمع أو الطرح نفسها على طرفي المتباينة، ولا يتغير اتجاه الرمز.",level)

            # Explore 4-2: algebra tiles / negative coefficient
            coef=1+(i%5); target=lo+i; rhs=-coef*target
            sign="≥" if i%2==0 else "<"
            ans=f"س ≤ {target}" if sign=="≥" else f"س > {target}"
            prompt=f"باستعمال فكرة بطاقات الجبر، ما حل المتباينة −{coef}س {sign} {rhs}؟"
            add(f"tiles-{level}-{i}",1,prompt,ans,[ans,f"س ≥ {target}",f"س < {target-1}",f"س ≤ {target+1}"],"نقسم على معامل سالب، لذلك نعكس اتجاه إشارة المتباينة.",level)

            # 4-2: multiplication/division, positive and negative divisors
            coef=1+(i%7); target=lo+i
            if i%2==0:
                prompt=f"ما حل المتباينة {coef}س ≥ {coef*target}؟"; ans=f"س ≥ {target}"
                exp="نقسم الطرفين على عدد موجب، لذلك يبقى اتجاه الإشارة كما هو."
            else:
                prompt=f"ما حل المتباينة −{coef}س > {-(coef*target)}؟"; ans=f"س < {target}"
                exp="نقسم الطرفين على عدد سالب، لذلك نعكس اتجاه الإشارة."
            add(f"multiply-{level}-{i}",2,prompt,ans,[ans,f"س ≤ {target}",f"س > {target+1}",f"س ≥ {target+1}"],exp,level)

            # 4-3: multi-step with distribution; coefficients selected to keep integer answers
            coef=2+(i%5); shift=lo+100+(i%7); target=lo+i; const=1+(i%9)
            rhs=coef*(target+shift)+const
            prompt=f"ما حل المتباينة {coef}(س + {shift}) + {const} > {rhs}؟"; ans=f"س > {target}"
            add(f"multi-{level}-{i}",3,prompt,ans,[ans,f"س < {target}",f"س ≥ {target+1}",f"س > {rhs}"],"نوزع المعامل، ثم نبسط الحدود المتشابهة، ونعزل س. المعامل موجب فلا تنعكس الإشارة.",level)

            # Explore 4-4: truth of compound statements joined by AND / OR
            x=lo+((i*7+13)%100); y=lo+100+((i*5+11)%100); left=(a>x); right=(b<=y)
            join="و" if i%2==0 else "أو"; truth=(left and right) if join=="و" else (left or right)
            ans="صح" if truth else "خطأ"
            prompt=f"إذا كانت س = {a} و ص = {b}، فهل العبارة (س > {x}) {join} (ص ≤ {y}) صحيحة؟"
            add(f"logic-{level}-{i}",4,prompt,ans,["صح","خطأ"],"في (و) يجب أن تصح العبارتان، وفي (أو) تكفي صحة واحدة على الأقل.",level)

            # 4-4: compound inequalities; alternating intersection and union
            low=lo+i; high=low+2+(i%8)
            if i%2==0:
                prompt=f"ما حل المتباينة المركبة س > {low} و س ≤ {high}؟"; ans=f"{low} < س ≤ {high}"
                choices=[ans,f"س < {low} أو س > {high}",f"{low} ≤ س ≤ {high}",f"{low} < س < {high}"]
                exp="أداة (و) تعني التقاطع؛ نأخذ القيم التي تحقق الشرطين معًا."
            else:
                prompt=f"ما حل المتباينة المركبة س < {low} أو س ≥ {high}؟"; ans=f"س < {low} أو س ≥ {high}"
                choices=[ans,f"{low} ≤ س < {high}",f"س > {low} و س < {high}",f"س ≤ {low} أو س > {high}"]
                exp="أداة (أو) تعني الاتحاد؛ يكفي تحقق أحد الشرطين."
            add(f"compound-{level}-{i}",5,prompt,ans,choices,exp,level)

            # 4-5: absolute value, with interval or union solutions
            center=lo+i; radius=1+(i%5)
            if i%2==0:
                prompt=f"ما حل المتباينة |س − {center}| < {radius}؟"
                ans=f"{center-radius} < س < {center+radius}"
                choices=[ans,f"س < {center-radius} أو س > {center+radius}",f"{center-radius} ≤ س ≤ {center+radius}",f"س > {center+radius}"]
                exp="القيمة المطلقة الأصغر من عدد موجب تعني أن س بين الحدين دون تضمينهما."
            else:
                prompt=f"ما حل المتباينة |س − {center}| ≥ {radius}؟"
                ans=f"س ≤ {center-radius} أو س ≥ {center+radius}"
                choices=[ans,f"{center-radius} ≤ س ≤ {center+radius}",f"{center-radius} < س < {center+radius}",f"س ≥ {center+radius}"]
                exp="القيمة المطلقة الأكبر من أو تساوي عددًا موجبًا تعني أن س خارج الفترة مع تضمين الحدين."
            add(f"absolute-{level}-{i}",6,prompt,ans,choices,exp,level)
    rng.shuffle(qs)
    return qs

QUESTIONS=build_questions()


@app.route("/")
def index():
    return render_template("index.html", lessons=LESSONS, total_questions=len(QUESTIONS))

def send_account_email(to_email, subject, body):
    """Send account email using the configured Gmail SMTP settings; Resend is an optional fallback."""
    mail_user = os.environ.get("MAIL_USERNAME", "").strip()
    mail_password = os.environ.get("MAIL_PASSWORD", "").strip().replace(" ", "")
    mail_host = os.environ.get("MAIL_SERVER", "smtp.gmail.com").strip().lower().rstrip(".")
    # Correct the common typo that appeared in the deployment settings.
    if mail_host in {"stmp.gmail.com", "stmp.gmail.com."}:
        mail_host = "smtp.gmail.com"
    mail_port = int(os.environ.get("MAIL_PORT", "587").strip() or "587")
    sender = os.environ.get("MAIL_FROM", "").strip() or mail_user

    if mail_user and mail_password and sender:
        try:
            message = EmailMessage()
            message["Subject"] = subject
            message["From"] = sender
            message["To"] = to_email
            message.set_content(body)
            with smtplib.SMTP(mail_host, mail_port, timeout=25) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                smtp.login(mail_user, mail_password)
                smtp.send_message(message)
            app.logger.info("Account email sent through SMTP.")
            return True
        except Exception:
            app.logger.exception("SMTP email delivery failed; checking optional Resend fallback.")

    # Optional fallback for deployments that also configure Resend.
    api_key = os.environ.get("RESEND_API_KEY", "").strip()
    resend_sender = os.environ.get("RESEND_FROM", "").strip()
    if api_key and resend_sender:
        payload = json.dumps({"from": resend_sender, "to": [to_email],
                              "subject": subject, "text": body}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.resend.com/emails", data=payload,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                if 200 <= response.status < 300:
                    app.logger.info("Account email accepted by Resend fallback.")
                    return True
        except urllib.error.HTTPError as exc:
            detail = exc.read(1000).decode("utf-8", "replace")
            app.logger.error("Resend rejected email (HTTP %s): %s", exc.code, detail)
        except Exception:
            app.logger.exception("Resend fallback failed.")

    if not (mail_user and mail_password):
        app.logger.error("Email is not configured: set MAIL_USERNAME and MAIL_PASSWORD in Render.")
    return False

def create_email_token(user_id,purpose,minutes=60):
    token=secrets.token_urlsafe(32); digest=__import__('hashlib').sha256(token.encode()).hexdigest()
    db().execute("DELETE FROM email_tokens WHERE user_id=? AND purpose=?",(user_id,purpose))
    db().execute("INSERT INTO email_tokens(user_id,token_hash,purpose,expires_at) VALUES(?,?,?,?)",
                 (user_id,digest,purpose,__import__('time').time()+minutes*60)); db().commit()
    return token

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username=request.form.get("username","").strip(); email=request.form.get("email","").strip().lower()
        password=request.form.get("password",""); avatar=request.form.get("avatar","🦊")
        if len(username)<3 or len(password)<8 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email):
            flash("تأكدي من اسم المستخدم (3 أحرف على الأقل)، والبريد، وكلمة المرور (8 أحرف على الأقل).","danger")
        else:
            try:
                cur=db().execute("INSERT INTO users(username,email,password,avatar,email_verified) VALUES(?,?,?,?,0)",
                    (username,email,generate_password_hash(password),avatar)); db().commit()
                token=create_email_token(cur.lastrowid,"verify",24*60)
                link=url_for("verify_email",token=token,_external=True)
                sent=send_account_email(email,"تأكيد بريدك في متبايناتي",f"مرحبًا {username}\nلتأكيد بريدك الإلكتروني افتحي الرابط التالي خلال 24 ساعة:\n{link}\nإذا لم تنشئي الحساب فتجاهلي الرسالة.")
                if sent: flash("أرسلنا رابط التحقق إلى بريدك الإلكتروني. افتحيه قبل تسجيل الدخول.","success")
                else: flash("تم إنشاء حسابك، لكن تعذّر إرسال رسالة التحقق الآن. حاولي طلب رابط جديد من خيار إعادة إرسال التحقق.","warning")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError: flash("اسم المستخدم أو البريد مستخدم بالفعل.","danger")
    return render_template("register.html")

@app.route("/verify-email/<token>")
def verify_email(token):
    digest=__import__('hashlib').sha256(token.encode()).hexdigest()
    row=db().execute("SELECT * FROM email_tokens WHERE token_hash=? AND purpose='verify' AND expires_at>?",(digest,__import__('time').time())).fetchone()
    if not row: flash("رابط التحقق غير صالح أو انتهت صلاحيته.","danger")
    else:
        db().execute("UPDATE users SET email_verified=1 WHERE id=?",(row["user_id"],))
        db().execute("DELETE FROM email_tokens WHERE user_id=? AND purpose='verify'",(row["user_id"],)); db().commit()
        flash("تم تأكيد بريدك الإلكتروني. يمكنك تسجيل الدخول الآن.","success")
    return redirect(url_for("login"))

@app.route("/resend-verification", methods=["GET","POST"])
def resend_verification():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower()
        u=db().execute("SELECT * FROM users WHERE lower(email)=? AND email_verified=0",(email,)).fetchone()
        if u:
            token=create_email_token(u["id"],"verify",24*60)
            link=url_for("verify_email",token=token,_external=True)
            sent=send_account_email(email,"رابط تأكيد متبايناتي",f"لتأكيد بريدك افتحي الرابط خلال 24 ساعة:\\n{link}")
            if sent:
                flash("تم إرسال رابط تأكيد جديد إلى بريدك الإلكتروني.","success")
            else:
                flash("تعذّر إرسال رسالة التحقق الآن. حاولي مرة أخرى لاحقًا.","warning")
        else:
            flash("إذا كان البريد مسجلًا وغير مؤكد، يمكنك طلب رابط تحقق جديد.","success")
    return render_template("email_form.html",mode="verify")


@app.route("/guest")
def guest_login():
    # Guest sessions are separate from registered accounts and store no personal data.
    session.clear()
    session["guest"] = True
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        identity=request.form.get("identity","").strip().lower()
        password=request.form.get("password","")
        u=db().execute("SELECT * FROM users WHERE lower(username)=? OR lower(email)=?",(identity,identity)).fetchone()
        if u and check_password_hash(u["password"],password):
            if not u["email_verified"]:
                flash("أكدي بريدك الإلكتروني أولًا. يمكنك طلب رابط تحقق جديد.","warning")
                return redirect(url_for("resend_verification"))
            session.clear()
            session["user_id"]=u["id"]
            return redirect(url_for("dashboard"))
        flash("بيانات الدخول غير صحيحة.","danger")
    return render_template("login.html")

@app.route("/forgot-password", methods=["GET","POST"])
def forgot_password():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower()
        u=db().execute("SELECT * FROM users WHERE lower(email)=? AND email_verified=1",(email,)).fetchone()
        if u:
            token=create_email_token(u["id"],"reset",30)
            link=url_for("reset_password",token=token,_external=True)
            sent=send_account_email(email,"إعادة تعيين كلمة مرور متبايناتي",f"لإنشاء كلمة مرور جديدة خلال 30 دقيقة افتحي الرابط:\\n{link}\\nإذا لم تطلبي ذلك فتجاهلي الرسالة.")
            if sent:
                flash("أرسلنا رابط إعادة تعيين كلمة المرور إلى بريدك الإلكتروني.","success")
            else:
                flash("تعذر إرسال الرسالة حاليًا. راجعي إعدادات خدمة البريد في Render.","danger")
        else:
            flash("إذا كان البريد مرتبطًا بحساب مؤكد، فستظهر لك رسالة عند طلب إعادة التعيين.","success")
    return render_template("email_form.html",mode="reset")


@app.route("/reset-password/<token>", methods=["GET","POST"])
def reset_password(token):
    digest=__import__('hashlib').sha256(token.encode()).hexdigest()
    row=db().execute("SELECT * FROM email_tokens WHERE token_hash=? AND purpose='reset' AND expires_at>?",(digest,__import__('time').time())).fetchone()
    if not row:
        flash("رابط إعادة التعيين غير صالح أو انتهت صلاحيته.","danger"); return redirect(url_for("forgot_password"))
    if request.method=="POST":
        password=request.form.get("password","")
        if len(password)<8: flash("كلمة المرور يجب أن تكون 8 أحرف على الأقل.","danger")
        else:
            db().execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(password),row["user_id"]))
            db().execute("DELETE FROM email_tokens WHERE user_id=? AND purpose='reset'",(row["user_id"],)); db().commit()
            flash("تم تحديث كلمة المرور. سجلي الدخول الآن.","success"); return redirect(url_for("login"))
    return render_template("reset_password.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    u=current_user()
    if u:
        done=db().execute("SELECT COUNT(*) n FROM attempts WHERE user_id=?",(u["id"],)).fetchone()["n"]
        correct=db().execute("SELECT COUNT(*) n FROM attempts WHERE user_id=? AND correct=1",(u["id"],)).fetchone()["n"]
    else:
        done=correct=0
    return render_template("dashboard.html", done=done, correct=correct, lessons=LESSONS)

@app.route("/lesson/<int:lesson_id>")
@login_required
def lesson(lesson_id):
    if lesson_id<0 or lesson_id>=len(LESSONS): return redirect(url_for("dashboard"))
    return render_template("lesson.html", lesson=LESSONS[lesson_id], lesson_id=lesson_id)

@app.route("/quiz")
@login_required
def quiz():
    lesson=request.args.get("lesson",type=int)
    difficulty=request.args.get("difficulty","beginner")
    if difficulty not in ("beginner","intermediate","advanced"): difficulty="beginner"
    pool=[q for q in QUESTIONS if (lesson is None or q["lesson"]==lesson) and q["difficulty"]==difficulty]
    if session.get("guest"):
        # Guests can practise repeatedly; their attempts are intentionally not saved.
        fresh=pool
    else:
        asked=db().execute("SELECT question_id FROM attempts WHERE user_id=?",(session["user_id"],)).fetchall()
        seen={r["question_id"] for r in asked}; fresh=[q for q in pool if q["id"] not in seen]
        if not fresh:
            flash("أنهيتِ جميع أسئلة هذا المستوى! اختاري مستوى آخر أو راجعي تقدمك.","success")
            return redirect(url_for("dashboard"))
    q=dict(random.choice(fresh))
    q["difficulty"]=difficulty
    if q["choices"]:
        q["choices"]=q["choices"][:]; random.shuffle(q["choices"])
    return render_template("quiz.html",q=q,lesson=lesson,difficulty=difficulty)

@app.route("/answer", methods=["POST"])
@login_required
def answer():
    qid=request.form.get("question_id")
    response=request.form.get("answer","").strip()
    q=next((x for x in QUESTIONS if x["id"]==qid),None)
    if not q: return redirect(url_for("quiz"))
    correct=(response.casefold()==q["answer"].casefold())
    u=current_user()
    if session.get("guest"):
        return render_template("result.html", q=q, response=response, correct=correct, earned=0, guest_result=True)
    existing=db().execute("SELECT id FROM attempts WHERE user_id=? AND question_id=?",(u["id"],qid)).fetchone()
    if not existing:
        db().execute("INSERT INTO attempts(user_id,question_id,correct) VALUES(?,?,?)",(u["id"],qid,int(correct)))
        if correct: db().execute("UPDATE users SET xp=xp+10 WHERE id=?",(u["id"],))
        db().commit()
    return render_template("result.html", q=q, response=response, correct=correct, earned=(10 if correct and not existing else 0), guest_result=False)

@app.route("/profile", methods=["GET","POST"])
@account_required
def profile():
    u=current_user()
    if request.method=="POST":
        avatar=request.form.get("avatar",u["avatar"])
        cropped=request.form.get("avatar_cropped","")
        if (cropped.startswith("data:image/png;base64,") or cropped.startswith("data:image/jpeg;base64,")) and ";base64," in cropped:
            try:
                header,data=cropped.split(",",1); ext="png" if "png" in header else "jpg" if "jpeg" in header else "webp"
                raw=base64.b64decode(data,validate=True)
                if len(raw)>2*1024*1024: raise ValueError("image too large")
                filename=secrets.token_hex(12)+"."+ext
                with open(os.path.join(UPLOAD_DIR,filename),"wb") as out: out.write(raw)
                avatar=url_for("static",filename="uploads/"+filename)
            except Exception: flash("تعذر حفظ الصورة المعدلة. جربي صورة أصغر.","danger")
        else:
            file=request.files.get("avatar_file")
            if file and file.filename:
                ext=file.filename.rsplit(".",1)[-1].lower() if "." in file.filename else ""
                if ext in ALLOWED_EXTENSIONS:
                    filename=secrets.token_hex(12)+"."+ext
                    file.save(os.path.join(UPLOAD_DIR,filename))
                    avatar=url_for("static",filename="uploads/"+filename)
                else: flash("صيغة الصورة غير مدعومة.","danger")
        db().execute("UPDATE users SET avatar=? WHERE id=?",(avatar,u["id"]))
        db().commit()
        flash("تم تحديث الملف الشخصي.","success")
        return redirect(url_for("profile"))
    return render_template("profile.html",u=u)

@app.route("/leaderboard")
def leaderboard():
    users=db().execute("SELECT username,xp FROM users ORDER BY xp DESC, username ASC LIMIT 100").fetchall()
    return render_template("leaderboard.html",users=users)

@app.route("/comments", methods=["GET", "POST"])
def comments():
    if request.method == "POST":
        if not session.get("user_id"):
            flash("سجّلي الدخول أولًا حتى تتمكني من كتابة تعليق.", "warning")
            return redirect(url_for("login"))
        content = request.form.get("content", "").strip()
        if not content:
            flash("اكتبي تعليقك أولًا.", "warning")
        elif len(content) > 500:
            flash("التعليق طويل جدًا. الحد الأقصى 500 حرف.", "danger")
        else:
            db().execute("INSERT INTO comments(user_id, content) VALUES(?, ?)",
                         (session["user_id"], content))
            db().commit()
            flash("تم نشر تعليقك للجميع ✨", "success")
            return redirect(url_for("comments"))
    rows = db().execute("""
        SELECT comments.id, comments.user_id, comments.content,
               comments.created_at, users.username
        FROM comments JOIN users ON users.id = comments.user_id
        ORDER BY comments.id DESC LIMIT 200
    """).fetchall()
    return render_template("comments.html", comments=rows)

@app.route("/comments/<int:comment_id>/delete", methods=["POST"])
@account_required
def delete_comment(comment_id):
    comment = db().execute("SELECT user_id FROM comments WHERE id=?", (comment_id,)).fetchone()
    if not comment:
        flash("التعليق غير موجود.", "warning")
    elif comment["user_id"] != session["user_id"]:
        flash("يمكنك حذف تعليقاتك أنتِ فقط.", "danger")
    else:
        db().execute("DELETE FROM comments WHERE id=?", (comment_id,))
        db().commit()
        flash("تم حذف تعليقك.", "success")
    return redirect(url_for("comments"))

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)),debug=True)
