import streamlit as st
from google import genai
from docx import Document
import io
import tempfile
import os

st.set_page_config(page_title="نظام التقارير الذكي", page_icon="📄", layout="centered")

st.markdown("""
<style>
    .stApp { direction: rtl; text-align: right; }
    .stTextArea textarea, .stTextInput input, .stNumberInput input { direction: rtl; text-align: right; }
</style>
""", unsafe_allow_html=True)

st.title("📄 نظام صياغة التقارير الاحترافية")
st.write("حوّل ملاحظاتك المكتوبة أو تسجيلاتك الصوتية إلى تقرير رسمي جاهز للتحميل بصيغة Word.")

api_key = st.secrets.get("GEMINI_API_KEY", "")

if not api_key:
    st.error("⚠️ لم يتم ضبط مفتاح API في إعدادات السيرفر (Secrets). يرجى إضافته أولاً.")
    st.stop()

col1, col2, col3 = st.columns(3)
with col1:
    report_type = st.selectbox("نوع التقرير:", [
        "تقرير إنجاز عمل يومي / أسبوعي",
        "محضر اجتماع رسمي (MOM)",
        "تقرير زيارة ميدانية / هندسية",
        "تقرير أكاديمي / بحثي"
    ])
with col2:
    tone = st.selectbox("أسلوب الصياغة:", [
        "رسمي وإداري رصين",
        "مختصر ومباشر (نقاط تنفيذية)",
        "تفصيلي وشامل"
    ])
with col3:
    num_lines = st.number_input("عدد الأسطر التقريبي:", min_value=5, max_value=100, value=15, step=5)

input_method = st.radio("طريقة إدخال البيانات:", ["كتابة ملاحظات نصية", "رفع تسجيل صوتي (MP3, WAV, M4A)"])

notes_text = ""
audio_file = None

if input_method == "كتابة ملاحظات نصية":
    notes_text = st.text_area("اكتب ملاحظاتك هنا بأي أسلوب (حتى لو بالعامية):", height=180, placeholder="مثال: اليوم زرنا فرع إربد، المبيعات ممتازة بس في نقص في البضاعة بالمستودع...")
else:
    audio_file = st.file_uploader("ارفع التسجيل الصوتي هنا:", type=["mp3", "wav", "m4a", "ogg"])

def create_word_doc(report_content, title):
    doc = Document()
    doc.add_heading(title, level=1)
    for line in report_content.split('\n'):
        if line.strip():
            clean_line = line.replace('**', '').replace('##', '').replace('#', '').strip()
            doc.add_paragraph(clean_line)
    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()

if st.button("🚀 إنشاء التقرير الآن", use_container_width=True):
    if input_method == "كتابة ملاحظات نصية" and not notes_text.strip():
        st.warning("يرجى كتابة بعض الملاحظات أولاً.")
    elif input_method == "رفع تسجيل صوتي (MP3, WAV, M4A)" and not audio_file:
        st.warning("يرجى رفع ملف صوتي أولاً.")
    else:
        with st.spinner("جاري تحليل البيانات وصياغة التقرير بدقة..."):
            try:
                client = genai.Client(api_key=api_key)
                
                system_instruction = f"""
                أنت خبير في كتابة التقارير الإدارية والمهنية باللغة العربية الفصحى.
                المطلوب: تحويل المدخلات (سواء كانت نصاً أو صوتاً) إلى ({report_type}) بأسلوب ({tone}).
                الطول المطلوب: اجعل التقرير في حدود ({num_lines}) سطراً تقريباً (التزم بهذا الطول قدر الإمكان).
                يجب أن يتضمن التقرير الهيكل التالي بوضوح:
                1. عنوان التقرير وتاريخه (اترك فراغاً للتاريخ).
                2. الملخص التنفيذي.
                3. التفاصيل والإنجازات الرئيسية (في نقاط منظمة).
                4. التحديات أو الملاحظات الهامة (إن وجدت).
                5. التوصيات والخطوات القادمة.
                ملاحظة: لا تخترع معلومات غير موجودة في المدخلات، والتزم بالدقة التامة.
                """

                if input_method == "كتابة ملاحظات نصية":
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=[system_instruction, f"الملاحظات الخام:\n{notes_text}"]
                    )
                else:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{audio_file.name.split('.')[-1]}") as tmp:
                        tmp.write(audio_file.getvalue())
                        tmp_path = tmp.name
                    
                    uploaded_audio = client.files.upload(file=tmp_path)
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=[system_instruction, uploaded_audio, "استمع للتسجيل الصوتي بدقة وحوله إلى التقرير المطلوب."]
                    )
                    os.remove(tmp_path)

                report_result = response.text
                st.success("✅ تم إعداد التقرير بنجاح!")
                st.markdown("---")
                st.markdown(report_result)
                st.markdown("---")

                word_bytes = create_word_doc(report_result, report_type)
                st.download_button(
                    label="📥 تحميل التقرير كملف Word (.docx)",
                    data=word_bytes,
                    file_name="التقرير_الرسمي.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )

            except Exception as e:
                st.error(f"حدث خطأ تقني: {e}")
