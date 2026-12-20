import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime, timezone
import csv, re, unicodedata

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
CAREERS_FILE = DATA_DIR / "careers_seed.csv"
FEEDBACK_FILE = DATA_DIR / "user_feedback.csv"
LEARNED_FILE = DATA_DIR / "validated_user_careers.csv"

st.set_page_config(page_title="Lumea AI", page_icon="✦", layout="centered")

# Minimal, image-free visual identity.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
:root { --ink:#29243a; --muted:#77718a; --lav:#8b78c8; --pale:#f4f0fb; --line:#e9e3f3; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background: linear-gradient(180deg,#fbfaff 0%,#ffffff 60%); }
.block-container { max-width: 850px; padding-top: 2.2rem; padding-bottom: 3rem; }
.brand { font-family:'Playfair Display',serif; font-size:2.6rem; letter-spacing:-1px; color:#62518f; margin:0; }
.tagline { color:#77718a; font-size:1rem; margin-top:-4px; }
.eyebrow { color:#8b78c8; font-size:.78rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }
.panel { background:#fff; border:1px solid #e9e3f3; border-radius:18px; padding:1.35rem; box-shadow:0 8px 28px rgba(70,54,110,.05); }
.reason { background:#f7f4fc; border-left:3px solid #9b89d0; padding:.8rem 1rem; border-radius:8px; margin:.45rem 0; }
.small-muted { color:#77718a; font-size:.88rem; }
div.stButton > button { border-radius:12px; min-height:2.8rem; font-weight:600; }
div[data-testid="stForm"] { border:1px solid #e9e3f3; border-radius:16px; padding:1rem; }
</style>
""", unsafe_allow_html=True)

def norm(x):
    x = str(x or "").strip().lower()
    x = unicodedata.normalize("NFKD", x)
    x = "".join(ch for ch in x if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", x).strip()

@st.cache_data
def load_careers():
    df = pd.read_csv(CAREERS_FILE).fillna("")
    return df

careers = load_careers()

def split_values(value):
    return [x.strip() for x in str(value).split(";") if x.strip()]

def career_label(row):
    fr = str(row.get("career_name_fr","")).strip()
    en = str(row.get("career_name_en","")).strip()
    ar = str(row.get("career_name_ar","")).strip()
    return fr or en or ar

def choose_recommendation(mbti, subject, hobby):
    # Transparent baseline similarity score: subject and hobby carry most weight.
    # MBTI is only a light exploratory signal, not a scientific predictor.
    scored = []
    subj_n, hobby_n = norm(subject), norm(hobby)
    for _, row in careers.iterrows():
        subjects = split_values(row["related_school_subjects"])
        hobbies = split_values(row["related_hobbies"])
        skills = split_values(row["key_skills"])
        subject_hit = any(norm(v) == subj_n or norm(v) in subj_n or subj_n in norm(v) for v in subjects) if subj_n else False
        hobby_hit = any(norm(v) in hobby_n or hobby_n in norm(v) for v in hobbies) if hobby_n else False
        score = (3 if subject_hit else 0) + (3 if hobby_hit else 0)
        # Small, explicitly limited MBTI tie-breaker only.
        tags = norm(row.get("work_style_tags",""))
        mbti = str(mbti).upper()
        if mbti and len(mbti) == 4:
            if mbti[0] == "E" and any(t in tags for t in ["social","collaborative","communicative"]): score += .25
            if mbti[0] == "I" and any(t in tags for t in ["focused","independent","analytical"]): score += .25
            if mbti[1] == "N" and any(t in tags for t in ["creative","curious","imaginative"]): score += .25
            if mbti[1] == "S" and any(t in tags for t in ["practical","precise","structured"]): score += .25
        if score > 0:
            scored.append((score, row))
    if not scored:
        # Fallback to a broad exploratory career suggestion rather than claiming certainty.
        row = careers.iloc[0]
        return row, ["ما لقيناش تطابقاً قوياً فالمعطيات الحالية؛ هاد الاقتراح استكشافي فقط."]
    scored.sort(key=lambda item: (item[0], career_label(item[1])), reverse=True)
    return scored[0][1], None

def validate_career(user_text):
    q = norm(user_text)
    if not q:
        return None
    for _, row in careers.iterrows():
        names = [row.get("career_name_en",""), row.get("career_name_fr",""), row.get("career_name_ar","")]
        if q in [norm(n) for n in names if str(n).strip()]:
            return row
    # Conservative partial match for small spelling variations.
    matches = []
    for _, row in careers.iterrows():
        for name in [row.get("career_name_en",""), row.get("career_name_fr",""), row.get("career_name_ar","")]:
            n = norm(name)
            if n and (q in n or n in q):
                matches.append(row)
                break
    return matches[0] if len(matches) == 1 else None

def append_row(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)

def save_feedback(answer, preferred=""):
    append_row(FEEDBACK_FILE, {
        "date_utc": datetime.now(timezone.utc).isoformat(),
        "mbti_type": st.session_state.get("mbti",""),
        "favorite_subject": st.session_state.get("subject",""),
        "hobby": st.session_state.get("hobby",""),
        "recommended_career_id": st.session_state.get("rec_id",""),
        "recommended_career": st.session_state.get("rec_name",""),
        "recommendation_accepted": answer,
        "user_preferred_career": preferred,
    })

def header():
    st.markdown('<p class="brand">Lumea</p><p class="tagline">Découvrez le métier qui vous correspond.</p>', unsafe_allow_html=True)
    st.divider()

def go(page):
    st.session_state.page = page
    st.rerun()

if "page" not in st.session_state: st.session_state.page = "home"
if "mbti" not in st.session_state: st.session_state.mbti = ""
if "subject" not in st.session_state: st.session_state.subject = ""
if "hobby" not in st.session_state: st.session_state.hobby = ""

header()
page = st.session_state.page

if page == "home":
    st.markdown('<p class="eyebrow">ORIENTATION PROFESSIONNELLE</p>', unsafe_allow_html=True)
    st.title("Et si vous découvriez votre voie ?")
    st.write("Lumea analyse vos préférences et vos centres d’intérêt pour vous proposer une piste professionnelle à explorer.")
    st.markdown('<div class="panel"><b>Comment ça marche ?</b><br><br>1. Répondez à trois questions simples.<br>2. Découvrez une suggestion de métier et les raisons du choix.<br>3. Donnez votre avis pour aider Lumea à enrichir ses données.</div>', unsafe_allow_html=True)
    st.write("")
    if st.button("Découvrir mon métier idéal  →", type="primary", use_container_width=True):
        go("questions")
    st.caption("Une suggestion d’orientation n’est pas une évaluation psychologique ni une garantie de réussite.")

elif page == "questions":
    st.markdown('<p class="eyebrow">ÉTAPE 1 SUR 2 · VOS PRÉFÉRENCES</p>', unsafe_allow_html=True)
    st.title("Parlons un peu de vous")
    mbti_options = ["Je ne connais pas mon type", "INTJ","INTP","ENTJ","ENTP","INFJ","INFP","ENFJ","ENFP",
                    "ISTJ","ISFJ","ESTJ","ESFJ","ISTP","ISFP","ESTP","ESFP"]
    with st.form("questions_form"):
        mbti = st.selectbox("Quel est votre type MBTI ?", mbti_options,
                            index=(mbti_options.index(st.session_state.mbti) if st.session_state.mbti in mbti_options else 0))
        subject_options = sorted({v for x in careers["related_school_subjects"] for v in split_values(x)})
        subject = st.selectbox("Quelle est votre matière préférée ?", subject_options)
        hobby_options = sorted({v for x in careers["related_hobbies"] for v in split_values(x)})
        hobby = st.selectbox("Quel est votre loisir préféré ?", hobby_options)
        submitted = st.form_submit_button("Voir ma recommandation  →", type="primary", use_container_width=True)
    if submitted:
        st.session_state.mbti = "" if mbti.startswith("Je ne connais") else mbti
        st.session_state.subject = subject
        st.session_state.hobby = hobby
        row, notes = choose_recommendation(st.session_state.mbti, subject, hobby)
        st.session_state.rec_id = str(row.get("career_id",""))
        st.session_state.rec_name = career_label(row)
        st.session_state.rec_row = row.to_dict()
        st.session_state.match_notes = notes
        go("results")
    if st.button("← Retour à l’accueil"):
        go("home")

elif page == "results":
    st.markdown('<p class="eyebrow">ÉTAPE 2 · VOTRE RÉSULTAT</p>', unsafe_allow_html=True)
    row = st.session_state.get("rec_row")
    if not row:
        st.warning("Veuillez répondre aux questions d’abord.")
        if st.button("Commencer"): go("questions")
        st.stop()

    st.title("Votre piste professionnelle")
    st.markdown(f'<div class="panel"><p class="eyebrow">MÉTIER SUGGÉRÉ</p><h2 style="color:#62518f;margin:.2rem 0">{st.session_state.rec_name}</h2><p class="small-muted">{row.get("career_name_ar","")}</p></div>', unsafe_allow_html=True)
    st.subheader("Pourquoi cette recommandation ?")
    subject_hits = [v for v in split_values(row.get("related_school_subjects","")) if norm(v) == norm(st.session_state.subject)]
    hobby_hits = [v for v in split_values(row.get("related_hobbies","")) if norm(v) == norm(st.session_state.hobby)]
    if subject_hits:
        st.markdown(f'<div class="reason"> <b>Votre matière préférée :</b> {st.session_state.subject}. Elle est associée à ce métier dans notre base de données.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="reason"><b>Votre matière préférée :</b> {st.session_state.subject}. Le lien avec ce métier n’est pas direct dans notre base actuelle.</div>', unsafe_allow_html=True)
    if hobby_hits:
        st.markdown(f'<div class="reason"><b>Votre loisir :</b> {st.session_state.hobby}. Il est également répertorié parmi les centres d’intérêt associés.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="reason"><b>Votre loisir :</b> {st.session_state.hobby}. Il n’existe pas encore de correspondance directe dans notre base.</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="reason"><b>Compétences liées :</b> {row.get("key_skills","").replace("; ",", ").replace(";",", ")}</div>', unsafe_allow_html=True)
    st.caption("Le MBTI est utilisé comme indice léger d’exploration, pas comme preuve scientifique ni comme critère qui détermine votre avenir.")
    st.divider()

    if not st.session_state.get("feedback_saved", False):
        st.subheader("Pensez-vous que ce métier pourrait vous correspondre ?")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Oui, tout à fait", type="primary", use_container_width=True):
                save_feedback("yes")
                st.session_state.feedback_saved = True
                st.session_state.feedback_answer = "yes"
                st.rerun()
        with c2:
            if st.button("Non, pas vraiment", use_container_width=True):
                st.session_state.feedback_answer = "no"
                st.rerun()
    else:
        st.success("Merci pour votre visite 😊")
        st.caption("Votre réponse a été enregistrée de manière locale dans le fichier de retours.")

    if st.session_state.get("feedback_answer") == "no" and not st.session_state.get("feedback_saved", False):
        st.write("Quel métier souhaitez-vous exercer et pensez-vous qu’il vous correspond ?")
        preferred = st.text_input("Votre métier souhaité", placeholder="Ex. : Psychologue")
        if st.button("Envoyer ma réponse", type="primary", use_container_width=True):
            if not preferred.strip():
                st.warning("Veuillez écrire un métier.")
            else:
                matched = validate_career(preferred)
                save_feedback("no", preferred.strip())
                if matched is not None:
                    append_row(LEARNED_FILE, {
                        "date_utc": datetime.now(timezone.utc).isoformat(),
                        "career_id": matched.get("career_id",""),
                        "career_name": career_label(matched),
                        "user_submitted_name": preferred.strip(),
                        "validation_status": "matched_to_curated_dataset",
                    })
                    st.session_state.feedback_saved = True
                    st.success("آها، أظن ذلك 😊 تم التحقق من المهنة وإضافتها إلى بيانات Lumea.")
                    st.info("سيتم الاحتفاظ بهذا الاختيار لتحسين قاعدة البيانات والتوصيات بعد مراجعته. هذا لا يعني أن النموذج أُعيد تدريبه تلقائياً.")
                else:
                    st.warning("شكراً على اقتراحك. لم أتمكن من التحقق من المهنة داخل قاعدة البيانات الحالية، لذلك لم أضفها إلى المهن المعتمدة. تم حفظ الاقتراح للمراجعة.")
                st.session_state.feedback_answer = ""
    if st.button("إعادة التجربة"):
        for k in ["mbti","subject","hobby","rec_id","rec_name","rec_row","match_notes","feedback_saved","feedback_answer"]:
            st.session_state.pop(k, None)
        st.session_state.page = "home"
        st.rerun()

st.divider()
st.caption("Lumea AI · Prototype de démonstration · Les recommandations sont indicatives.")
