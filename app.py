
import os, sqlite3, random, secrets, re
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "motabayinati.db"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(BASE_DIR, "static", "uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-publishing")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

LESSONS = [
    {"title":"التهيئة للفصل الرابع: المتباينات الخطية","summary":"نتعرف على معنى المتباينة والفرق بينها وبين المعادلة، وكيف نمثل الحل على خط الأعداد.",
     "body":["المتباينة جملة رياضية تقارن بين مقدارين باستعمال الرموز: < أو > أو ≤ أو ≥.","المعادلة تحتوي على علامة =، أما المتباينة فتعبّر عن أن مقدارًا أكبر أو أصغر من مقدار آخر.","مثال: x + 3 > 7 تعني أن قيمة x أكبر من 4.","عند تمثيل x > 4 على خط الأعداد نضع دائرة مفتوحة عند 4 وسهمًا إلى اليمين. أما x ≥ 4 فنضع دائرة مغلقة."],
     "example":"x + 3 > 7  ⟶  x > 4"},
    {"title":"حل المتباينات بالجمع أو الطرح","summary":"نستخدم خاصية الجمع أو الطرح لإبقاء المتغير وحده، مع إجراء العملية نفسها على الطرفين.",
     "body":["يمكن إضافة العدد نفسه إلى طرفي المتباينة أو طرحه منهما دون تغيير اتجاه الرمز.","الهدف هو عزل المتغير في طرف واحد.","مثال: x − 5 < 8. نضيف 5 للطرفين: x < 13.","تحقق بالتعويض بقيمة تحقق الحل، مثل 10: ‏10 − 5 < 8 صحيحة."],
     "example":"x − 5 < 8  ⟶  x < 13"},
    {"title":"حل المتباينات بالضرب أو القسمة","summary":"نقسم أو نضرب الطرفين بالعدد نفسه، وننتبه إلى حالة العدد السالب.",
     "body":["الضرب أو القسمة في عدد موجب لا يغير اتجاه رمز المتباينة.","الضرب أو القسمة في عدد سالب يعكس اتجاه الرمز.","مثال: 3x ≤ 12. نقسم على 3 فنحصل على x ≤ 4.","مثال: −2x > 8. نقسم على −2 ونعكس الرمز: x < −4."],
     "example":"−2x > 8  ⟶  x < −4"},
    {"title":"استكشاف: استعمال الجبر لحل المتباينات","summary":"نحوّل المسألة اللفظية إلى متباينة ثم نحلها ونفسر الناتج.",
     "body":["اقرئي المسألة وحددي الكمية المجهولة.","اكتبي علاقة المقارنة باستعمال رمز المتباينة المناسب.","حلّي المتباينة بخطوات صحيحة.","فسّري الحل في سياق المسألة، وانتبهِي إذا كانت الكمية عددًا صحيحًا."],
     "example":"معك 20 ريالًا وتريدين شراء دفاتر سعر الواحد 4 ريالات. إذا كان n عدد الدفاتر: 4n ≤ 20، إذن n ≤ 5."},
    {"title":"قراءة العبارات الجبرية المركبة","summary":"نقرأ العبارات التي تحتوي على أكثر من عملية ونحدد ترتيب العمليات.",
     "body":["نقرأ 3x + 2 مثلًا: ثلاثة أمثال العدد x ثم نضيف 2.","في التعبير 2(x + 4) نبدأ بما داخل القوسين ثم نضرب في 2.","عند ترجمة الكلمات: مجموع تعني جمع، الفرق تعني طرح، حاصل الضرب يعني ضرب، وناتج القسمة يعني قسمة.","انتبهي إلى الفرق بين: خمسة أقل من x (أي x − 5)، وخمسة أقل من أو يساوي x."],
     "example":"ضعف عدد زائد 7 يُكتب: 2x + 7"},
    {"title":"حل المتباينات المتعددة الخطوات","summary":"نبسّط الطرفين ونستخدم التوزيع ثم نجمع الحدود المتشابهة ونعزل المتغير.",
     "body":["ابدئي بفك الأقواس باستعمال خاصية التوزيع عند الحاجة.","اجمعي الحدود المتشابهة في كل طرف.","انقلي حدود المتغير إلى طرف والثوابت إلى الطرف الآخر باستخدام الجمع أو الطرح.","اقسمي أو اضربي لعزل المتغير، مع عكس الرمز إذا استعملتِ عددًا سالبًا."],
     "example":"2x + 3 > 11 ⟶ 2x > 8 ⟶ x > 4"},
    {"title":"حل المتباينات المركبة","summary":"المتباينة المركبة تتكون من متباينتين مرتبطتين بكلمة و أو أو.",
     "body":["في المتباينة المرتبطة بـ(و) يجب أن يحقق الحل الشرطين معًا، وغالبًا يكون الحل بين حدين.","في المتباينة المرتبطة بـ(أو) يكفي أن يحقق الحل أحد الشرطين، وقد يمتد الحل إلى جهتين.","مثال: 2 < x ≤ 6 تعني أن x أكبر من 2 وأقل من أو يساوي 6.","حلّي كل جزء مع المحافظة على العلاقة بين الجزأين."],
     "example":"2 < x ≤ 6"},
    {"title":"حل المتباينات التي تتضمن القيمة المطلقة","summary":"نستخدم معنى القيمة المطلقة باعتبارها المسافة عن الصفر.",
     "body":["القيمة المطلقة |x| تمثل بُعد العدد عن الصفر، لذلك لا تكون سالبة.","إذا كان |x| < a حيث a موجب، فإن −a < x < a.","إذا كان |x| > a حيث a موجب، فإن x < −a أو x > a.","مثال: |x| ≤ 3 تعني −3 ≤ x ≤ 3."],
     "example":"|x| < 4  ⟶  −4 < x < 4"}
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
        xp INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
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
    conn.commit()
    conn.close()

init_db()

def level_for(xp):
    return min(50, xp // 100 + 1)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("سجّلي الدخول أولًا للمتابعة.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def current_user():
    if not session.get("user_id"): return None
    return db().execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

@app.context_processor
def inject_user():
    u = current_user()
    return {"user":u, "level_for":level_for}

def build_questions():
    qs=[]
    def add(qid, lesson, kind, prompt, answer, choices=None, explanation=""):
        qs.append({"id":qid,"lesson":lesson,"kind":kind,"prompt":prompt,"answer":str(answer),
                   "choices":choices or [],"explanation":explanation})
    # More than 500 deterministic, distinct generated questions spread over lesson skills.
    for i in range(1, 81):
        a=(i%17)+2; b=(i%11)+1; c=a+b
        add(f"l2-{i}",1,"اختيار من متعدد",f"إذا كان x − {b} > {a}، فما الحل؟",f"x > {c}",
            [f"x > {c}",f"x < {c}",f"x > {a-b}",f"x ≥ {c}"],"نضيف العدد المطروح إلى الطرفين.")
    for i in range(1, 81):
        a=(i%13)+2; b=(i%9)+1; c=a-b
        add(f"l2tf-{i}",1,"صح أو خطأ",f"حل المتباينة x + {b} ≤ {a} هو x ≤ {c}.", "صح",
            ["صح","خطأ"],"نطرح العدد نفسه من الطرفين.")
    for i in range(1, 81):
        a=(i%9)+2; b=(i%7)+1; c=a*b
        add(f"l3-{i}",2,"اختيار من متعدد",f"إذا كان {a}x ≥ {c}، فما الحل؟",f"x ≥ {b}",
            [f"x ≥ {b}",f"x ≤ {b}",f"x ≥ {c}",f"x > {b}"],"نقسم الطرفين على عدد موجب فلا يتغير اتجاه الرمز.")
    for i in range(1, 81):
        a=(i%8)+2; b=(i%6)+1; c=-(a*b)
        # Negative coefficient: -a*x < c => x > b
        add(f"l3neg-{i}",2,"اختيار من متعدد",f"إذا كان −{a}x < {c}، فما الحل؟",f"x > {b}",
            [f"x > {b}",f"x < {b}",f"x ≥ {b}",f"x > {-b}"],"نقسم على عدد سالب، لذلك نعكس اتجاه المتباينة.")
    for i in range(1, 61):
        a=(i%10)+2; b=(i%8)+1; c=a*b
        add(f"multi-{i}",5,"اختيار من متعدد",f"حل المتباينة {a}x + {b} > {c+b} هو:",f"x > {c//a}",
            [f"x > {c//a}",f"x < {c//a}",f"x ≥ {c//a}",f"x > {c}"],"نطرح الحد الثابت ثم نقسم على معامل x.")
    for i in range(1, 61):
        a=(i%9)+2; b=(i%5)+1
        add(f"abs-{i}",7,"اختيار من متعدد",f"ما حل المتباينة |x| < {a}؟",f"−{a} < x < {a}",
            [f"−{a} < x < {a}",f"x < −{a} أو x > {a}",f"x > {a}",f"x ≤ {a}"],"القيمة المطلقة الأصغر من عدد موجب تعني أن x بين العددين السالب والموجب.")
    for i in range(1, 41):
        a=(i%8)+2; b=(i%6)+1
        add(f"compound-{i}",6,"اختيار من متعدد",f"ما معنى المتباينة {b} < x ≤ {a+b}؟","x أكبر من الحد الأصغر وأقل من أو يساوي الحد الأكبر",
            ["x أكبر من الحد الأصغر وأقل من أو يساوي الحد الأكبر","x يساوي الحدين","x أصغر من الحدين","x أكبر من الحدين"],"في المتباينة المركبة نقرأ الشرطين معًا.")
    for i in range(1, 41):
        a=(i%15)+3; b=(i%7)+1; ans=a-b
        add(f"written-{i}",3,"إجابة قصيرة",f"اكتبي حل المتباينة: x + {b} ≥ {a}. (اكتبي مثلًا: x ≥ 4)",f"x ≥ {ans}",None,"نطرح العدد المضاف من الطرفين.")
    for i in range(1, 41):
        a=(i%12)+2; b=(i%5)+1
        add(f"word-{i}",3,"إجابة قصيرة",f"معك {a*5} ريالًا، وسعر القلم {5} ريالات. اكتبي أكبر عدد من الأقلام يمكن شراؤه على صورة n ≤ ؟",str(a),None,"نقسم المبلغ الكلي على سعر القلم الواحد.")
    return qs

QUESTIONS=build_questions()
random.seed(1448)
random.shuffle(QUESTIONS)

@app.route("/")
def index():
    return render_template("index.html", lessons=LESSONS, total_questions=len(QUESTIONS))

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username=request.form.get("username","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        avatar=request.form.get("avatar","🦊")
        if len(username)<3 or len(password)<6 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email):
            flash("تأكدي من اسم المستخدم (3 أحرف على الأقل)، والبريد، وكلمة المرور (6 أحرف على الأقل).","danger")
        else:
            try:
                db().execute("INSERT INTO users(username,email,password,avatar) VALUES(?,?,?,?)",
                    (username,email,generate_password_hash(password),avatar))
                db().commit()
                u=db().execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()
                session["user_id"]=u["id"]
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("اسم المستخدم أو البريد مستخدم بالفعل.","danger")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        identity=request.form.get("identity","").strip().lower()
        password=request.form.get("password","")
        u=db().execute("SELECT * FROM users WHERE lower(username)=? OR lower(email)=?",(identity,identity)).fetchone()
        if u and check_password_hash(u["password"],password):
            session["user_id"]=u["id"]
            return redirect(url_for("dashboard"))
        flash("بيانات الدخول غير صحيحة.","danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    u=current_user()
    done=db().execute("SELECT COUNT(*) n FROM attempts WHERE user_id=?",(u["id"],)).fetchone()["n"]
    correct=db().execute("SELECT COUNT(*) n FROM attempts WHERE user_id=? AND correct=1",(u["id"],)).fetchone()["n"]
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
    pool=[q for q in QUESTIONS if lesson is None or q["lesson"]==lesson]
    if not pool: pool=QUESTIONS
    asked=db().execute("SELECT question_id FROM attempts WHERE user_id=?",(session["user_id"],)).fetchall()
    seen={r["question_id"] for r in asked}
    fresh=[q for q in pool if q["id"] not in seen]
    q=random.choice(fresh or pool)
    return render_template("quiz.html", q=q, lesson=lesson)

@app.route("/answer", methods=["POST"])
@login_required
def answer():
    qid=request.form.get("question_id")
    response=request.form.get("answer","").strip()
    q=next((x for x in QUESTIONS if x["id"]==qid),None)
    if not q: return redirect(url_for("quiz"))
    correct=(response.casefold()==q["answer"].casefold())
    u=current_user()
    existing=db().execute("SELECT id FROM attempts WHERE user_id=? AND question_id=?",(u["id"],qid)).fetchone()
    if not existing:
        db().execute("INSERT INTO attempts(user_id,question_id,correct) VALUES(?,?,?)",(u["id"],qid,int(correct)))
        if correct: db().execute("UPDATE users SET xp=xp+10 WHERE id=?",(u["id"],))
        db().commit()
    return render_template("result.html", q=q, response=response, correct=correct, earned=(10 if correct and not existing else 0))

@app.route("/profile", methods=["GET","POST"])
@login_required
def profile():
    u=current_user()
    if request.method=="POST":
        avatar=request.form.get("avatar",u["avatar"])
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
    users=db().execute("SELECT username,avatar,xp FROM users ORDER BY xp DESC, username ASC LIMIT 100").fetchall()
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
               comments.created_at, users.username, users.avatar
        FROM comments JOIN users ON users.id = comments.user_id
        ORDER BY comments.id DESC LIMIT 200
    """).fetchall()
    return render_template("comments.html", comments=rows)

@app.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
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
