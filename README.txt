متبايناتي - إعداد البريد الإلكتروني

إرسال رسائل التحقق واستعادة كلمة المرور يعمل عبر Gmail SMTP باستخدام متغيرات Render التالية:

MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=عنوان Gmail الكامل
MAIL_PASSWORD=كلمة مرور تطبيق Google (App Password)
MAIL_FROM=عنوان Gmail نفسه
SECRET_KEY=مفتاح سري طويل

مهم:
- استخدمي كلمة مرور تطبيق Google، وليس كلمة مرور حساب Gmail العادية.
- لا تضعي أسرار البريد داخل ملفات المشروع أو GitHub. أضيفيها من Render > الخدمة > Environment.
- لا تشاركي MAIL_PASSWORD أو SECRET_KEY مع أي شخص.
- الكود يصحح تلقائيًا كتابة stmp.gmail.com إلى smtp.gmail.com.
- يمكن إضافة RESEND_API_KEY و RESEND_FROM اختياريًا كخدمة احتياطية، لكنهما غير مطلوبين عند نجاح Gmail SMTP.

بعد تحديث الملفات في GitHub، أعيدي النشر على Render ثم اختبري إرسال رسالة تحقق.
