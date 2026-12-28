"""Run:  streamlit run app.py"""
import os, uuid
import streamlit as st
import core
import paper
import litmap
import guide

st.set_page_config(page_title="مرشد الورقة القصيرة")
st.markdown("""<style>
.stApp{direction:rtl;text-align:right}
code,pre{direction:ltr;text-align:left}
textarea,input{unicode-bidi:plaintext;text-align:start}
</style>""", unsafe_allow_html=True)
st.title("مرشد الورقة القصيرة")

ss = st.session_state
ss.setdefault("session", uuid.uuid4().hex[:8])
name = st.text_input("اسم المشروع", "my-paper")
p = core.Project(name)

with st.expander("المفاتيح (لا تُحفظ)"):
    api_key = os.getenv("GROQ_API_KEY") or st.text_input("مفتاح Groq", type="password")
    oa_key = os.getenv("OPENALEX_API_KEY") or st.text_input("مفتاح OpenAlex", type="password")
sources = paper.load(p, "sources.json", {})

start_tab, card_tab, src_tab, map_tab, write_tab, chat_tab, log_tab = st.tabs(
    ["ابدأ من فكرة", "البطاقة", "المصادر", "المقارنة والخارطة", "الكتابة", "الحوار", "السجل"])

with card_tab:
    missing = p.gate()
    if missing:
        st.warning("بوابة الجدوى لم تُجتز:\n\n" + "\n".join(f"- {m}" for m in missing))
    else:
        st.success("اجتزت بوابة الجدوى. الحكم بأن البحث يستحق يبقى لك.")
    for m in p.problems() + paper.card_problems(p):
        st.info(m)
    if not p.locked and st.button("بدأت أرى نتائج الاختبار (يقفل معيار الفشل)"):
        p.locked = True
        p.log(ss.session, "lock")
        p.save()
        st.rerun()
    key = st.selectbox("الخانة", list(core.FIELDS), format_func=lambda k: core.FIELDS[k][0])
    f = p.card[key]
    with st.form(f"{p.dir.name}-{key}"):
        uid = f"{p.dir.name}-{key}"
        value = st.text_area(core.FIELDS[key][1], f["value"], key=uid + "v")
        status = st.radio("الحالة", core.STATUSES, core.STATUSES.index(f["status"]),
                          horizontal=True, key=uid + "s")
        source = st.text_input("المصدر (DOI أو رابط أو اسم المختص)", f["source"], key=uid + "o")
        picked = st.multiselect("أو أضف من مصادرك", list(sources), key=uid + "m")
        reason = st.text_input("سبب التغيير", key=uid + "r")
        if st.form_submit_button("احفظ الخانة"):
            source = "; ".join([source] * bool(source) + [f"[{k}]" for k in picked if f"[{k}]" not in source])
            error = p.update(ss.session, key, value, status, source, reason)
            if error:
                st.error(error)
            else:
                st.rerun()

with chat_tab:
    st.caption("ما تكتبه مع البطاقة يُرسل إلى مزود النموذج. لا تضع بيانات مشاركين.")
    mode = st.radio("ماذا تريد؟", list(core.MODES), horizontal=True)
    chats = [e for e in p.events() if e["event"] == "chat"]
    for e in chats[-6:]:
        st.chat_message("user").write(e["input"])
        st.chat_message("assistant").write(e["reply"])
    if chats:
        why = st.text_input("رأيك في الرد الأخير (اختياري)", key=f"why{len(chats)}")
        a, b = st.columns(2)
        decision = "accepted" if a.button("قبلت") else "rejected" if b.button("رفضت") else None
        if decision:
            p.log(ss.session, "decision", decision=decision, reason=why, about=chats[-1]["time"])
            st.toast("سُجّل قرارك")
    text = st.chat_input("اكتب هنا")
    if text:
        if not api_key:
            st.error("أدخل مفتاح Groq أولاً.")
        else:
            try:
                with st.spinner("يفكر…"):
                    reply, model = core.ask_model(p.messages(mode, text), api_key)
                p.log(ss.session, "chat", mode=mode, model=model, input=text, reply=reply)
                st.rerun()
            except RuntimeError as error:
                p.log(ss.session, "error", message=str(error))
                st.error(f"{error} (نصك: {text})")

with log_tab:
    st.text_area("بيان استخدام الذكاء الاصطناعي", p.ai_statement())
    if p.log_file.exists():
        st.download_button("نزّل السجل", p.log_file.read_bytes(), "log.jsonl")
    for e in reversed(p.events()[-30:]):
        st.json(e, expanded=False)

with src_tab:
    query = st.text_input("كلمات مفتاحية بالإنكليزية، أو DOI")
    since = st.number_input("من سنة", 1990, 2030, 2022)
    if st.button("ابحث") and query:
        try:
            found, count = paper.search(query, oa_key, since)
            ss.found = found
            p.log(ss.session, "search", query=query, since=since, count=count)
            st.caption(f"{count} نتيجة، تظهر أول {len(found)}.")
        except RuntimeError as error:
            st.error(str(error))
    for i, s in enumerate(ss.get("found", [])):
        with st.expander(("⚠ مسحوب: " if s["retracted"] else "") + f"{s['title']} ({s['year']})"):
            st.write(f"{', '.join(s['authors'][:4])} | {s['venue']} | {s['doi']}")
            st.write(s["abstract"] or "لا ملخص متاح.")
            if st.button("أضف إلى مصادري", key=f"add{i}"):
                if paper.add_source(p, ss.session, s):
                    st.rerun()
                st.info("موجود في مصادرك.")
    with st.expander("أضف ورقة يدوياً (غير منشورة أو غير موجودة في OpenAlex)"):
        with st.form(f"{p.dir.name}-manual", clear_on_submit=True):
            m_title = st.text_input("العنوان")
            m_author = st.text_input("المؤلفون، تفصلهم فاصلة إنكليزية")
            m_year = st.number_input("السنة", 1950, 2030, 2026)
            m_abstract = st.text_area("الملخص (اختياري)")
            if st.form_submit_button("أضف"):
                authors = [a.strip() for a in m_author.split(",") if a.strip()]
                if not m_title.strip() or not authors:
                    st.error("العنوان والمؤلف مطلوبان.")
                elif paper.add_source(p, ss.session, {"title": m_title.strip(), "authors": authors, "year": int(m_year),
                        "venue": "", "doi": "", "type": "manual", "abstract": m_abstract.strip(), "retracted": False}):
                    st.rerun()
    st.subheader(f"مصادري ({len(sources)})")
    if sources:
        k = st.selectbox("المصدر", list(sources))
        s = sources[k]
        st.write(s["title"])
        if s["doi"]:
            st.write("https://doi.org/" + s["doi"])
        with st.form(f"{p.dir.name}-src-{k}"):
            read = st.radio("ماذا قرأت؟", paper.READ, paper.READ.index(s["read"]), horizontal=True)
            note = st.text_area("ماذا فعلوا، وتحت أي افتراض، وأين القصور؟", s["note"])
            if st.form_submit_button("احفظ الملاحظة"):
                paper.update_source(p, ss.session, k, read, note)
                st.rerun()
        st.download_button("نزّل sources.bib", paper.bibtex(p), "sources.bib")

def keep(sec, key):
    paper.save_section(p, ss.session, sec, ss[key])

def adopt(sec, key):
    ss[key] = ss.pop("out")[2]
    keep(sec, key)
    p.log(ss.session, "decision", decision="accepted", about=sec)

with write_tab:
    if p.gate():
        st.warning("بوابة الجدوى لم تُجتز بعد، فقد يتغير ما تكتبه.")
    lang = st.radio("لغة الورقة", ["English", "Arabic"], horizontal=True)
    total = st.number_input("كلمات المتن (من تعليمات المؤلفين)", 800, 8000, 2500, 100)
    draft = paper.load(p, "draft.json", {})
    st.table([{"القسم": v[1], "المخطط": paper.budget(k, total),
               "المكتوب": len(draft.get("text", {}).get(k, "").split())} for k, v in paper.SECTIONS.items()])
    results = st.text_area("نتائجك الفعلية (حفظها يقفل معيار الفشل)", draft.get("results", ""),
                           key=f"{p.dir.name}-results")
    if st.button("احفظ النتائج"):
        paper.save_results(p, ss.session, results)
        st.rerun()
    sec = st.selectbox("القسم", list(paper.SECTIONS), format_func=lambda k: paper.SECTIONS[k][1])
    key = f"{p.dir.name}-{sec}-text"
    if key not in ss:
        ss[key] = draft.get("text", {}).get(sec, "")
    st.caption("يعتمد على: " + "، ".join(core.FIELDS[f][0] for f in paper.SECTIONS[sec][3]))
    text = st.text_area("النص (يُحفظ عند الخروج من الخانة)", key=key, height=300,
                        on_change=keep, args=(sec, key))
    for m in paper.check(p, sec, text, total):
        st.warning(m)
    action = None
    for column, (name, label) in zip(st.columns(3), [("draft", "مسودة أولية"), ("critique", "انقد القسم"), ("edit", "حرر لغتي")]):
        if column.button(label):
            action = name
    if action:
        if not api_key:
            st.error("أدخل مفتاح Groq أولاً.")
        elif action != "draft" and not text.strip():
            st.error("اكتب نصاً أولاً.")
        else:
            try:
                with st.spinner("يكتب…"):
                    reply, model = core.ask_model(paper.messages(p, sec, action, text, lang, total), api_key)
                ss.out = (p.dir.name, sec, reply, action)
                p.log(ss.session, "write", mode=paper.ACTIONS[action], model=model, section=sec, reply=reply)
            except RuntimeError as error:
                st.error(str(error))
    out = ss.get("out")
    if out and out[:2] == (p.dir.name, sec):
        st.text_area("اقتراح النموذج", out[2], height=250, disabled=True)
        if out[3] != "critique":
            for m in paper.check(p, sec, out[2], total):
                st.info("في الاقتراح: " + m)
            st.button("اعتمد الاقتراح بدل نصي", on_click=adopt, args=(sec, key))
    st.download_button("نزّل المسودة", paper.export_md(p, lang), "draft.md")

with map_tab:
    if not sources:
        st.info("أضف مصادر أولاً.")
    else:
        k = st.selectbox("الورقة", list(sources), key=f"{p.dir.name}-mk")
        s = sources[k]
        how = st.radio("من أين النص؟", ["ملف PDF عندي", "النسخة الكاملة من OpenAlex", "الملخص فقط"], horizontal=True)
        pdf = st.file_uploader("PDF", type="pdf", key=f"{p.dir.name}-{k}-pdf") if how == "ملف PDF عندي" else None
        st.caption("يُرسل نص الورقة إلى Groq. راجع شروط الناشر قبل رفع ملفات الاشتراك.")
        if st.button("استخلص من الورقة"):
            done = False
            try:
                if not api_key:
                    raise RuntimeError("أدخل مفتاح Groq أولاً.")
                if how == "ملف PDF عندي":
                    parts = litmap.pdf_parts(pdf.getvalue()) if pdf else []
                elif how == "الملخص فقط":
                    parts = [("الملخص", s["abstract"])] if s["abstract"] else []
                elif s.get("id"):
                    parts = litmap.fetch_tei(s["id"], oa_key)
                else:
                    raise RuntimeError("اضغط «حدّث الخارطة» أولاً لجلب معرف الورقة.")
                if not parts:
                    raise RuntimeError("لا يوجد نص قابل للقراءة (ملف مفقود أو ممسوح ضوئياً).")
                result = litmap.extract(parts, api_key, st.progress(0.0).progress)
                litmap.save(p, ss.session, k, "الملخص" if how == "الملخص فقط" else "النص الكامل", result)
                done = True
            except RuntimeError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"تعذرت قراءة الملف: {error}")
            if done:
                st.rerun()
        ex = paper.load(p, "extracts.json", {}).get(k)
        if ex:
            st.caption(f"{len(ex['items'])} معلومة موثقة، ورُفض {ex['rejected']} لعدم تطابق الاقتباس أو الأرقام. "
                       f"قُرئ {ex['done']} من {ex['parts']} أجزاء. {ex['stopped']}")
            with st.expander("الاقتباسات ومواضعها"):
                for item in ex["items"]:
                    st.write(f"{litmap.FIELDS[item['field']]} ({item['where']}): {item['note']}")
                    st.text(item["quote"])
        rows = litmap.matrix(p)
        if rows:
            st.subheader("مصفوفة المقارنة")
            st.table(rows)
            st.download_button("نزّل المصفوفة (Excel)", litmap.to_csv(rows), "matrix.csv")
            st.download_button("نزّل التفاصيل مع الاقتباسات", litmap.to_csv(litmap.details(p)), "details.csv")
        st.subheader("خارطة الأعمال")
        if st.button("حدّث الخارطة"):
            try:
                missing = litmap.refresh(p, oa_key)
                if missing:
                    st.warning("لا بيانات مراجع لـ: " + "، ".join(missing))
            except RuntimeError as error:
                st.error(str(error))
        st.graphviz_chart(litmap.graph(p))
        st.caption("سهم متصل: يستشهد بـ. خط متقطع: عدد المراجع المشتركة. رمادي: أساس يشترك فيه أكثر من مصدر. "
                   "العلاقة استشهادية، ولا تعني اتفاقاً أو تعارضاً.")

with start_tab:
    pid = p.dir.name
    state = paper.load(p, "idea.json", {})
    st.caption("الأداة تقترح، وأنت تقرر. كل اقتراح يدخل البطاقة «تخميناً». ما تكتبه يُرسل إلى Groq.")
    idea = st.text_area("١. فكرتك كما هي", state.get("idea", ""), key=f"{pid}-idea")
    prop = state.get("proposal")
    if prop and prop["question"]:
        st.info("سؤال لك: " + prop["question"])
    answer = st.text_input("جوابك أو اعتراضك (اختياري)", key=f"{pid}-answer-{state.get('round', 0)}")
    if st.button("ناقش واقترح البطاقة"):
        if not api_key or not idea.strip():
            st.error("أدخل مفتاح Groq وفكرتك.")
        else:
            try:
                with st.spinner("يفكر…"):
                    guide.propose(p, ss.session, idea, answer, api_key)
                st.rerun()
            except RuntimeError as error:
                st.error(str(error))
    if prop:
        st.subheader("٢. البطاقة المقترحة")
        for field, item in prop["fields"].items():
            current = p.card[field]
            with st.expander(core.FIELDS[field][0] + (" — في البطاقة قيمة" if current["value"] else "")):
                if current["value"]:
                    st.caption(f"الحالي ({current['status']}): {current['value']}")
                st.caption("السبب: " + str(item.get("why", "")))
                value = st.text_area("عدّل قبل الاعتماد", str(item["value"]), key=f"{pid}-p-{field}-{state['round']}")
                if st.button("اعتمد كتخمين", key=f"{pid}-a-{field}"):
                    error = guide.accept(p, ss.session, field, value)
                    if error:
                        st.error(error)
                    else:
                        st.rerun()
        st.subheader("٣. البحث عن الأوراق")
        queries = st.text_area("عبارات البحث (سطر لكل عبارة)", "\n".join(prop["queries"]), key=f"{pid}-q-{state['round']}")
        since_year = st.number_input("من سنة", 1990, 2030, 2022, key=f"{pid}-since")
        if st.button("ابحث بكل العبارات"):
            try:
                guide.search_all(p, ss.session, [q for q in queries.splitlines() if q.strip()], oa_key, since_year)
                st.rerun()
            except RuntimeError as error:
                st.error(str(error))
    candidates = paper.load(p, "candidates.json", [])
    if candidates:
        picked = []
        for i, work in enumerate(candidates):
            if st.checkbox(f"{work['title']} ({work['year']}) {work['venue']}", key=f"{pid}-c-{i}-{work['doi']}"):
                picked.append(work)
            st.caption(work["abstract"][:250])
        if st.button("أضف المختارة إلى المصادر"):
            for work in picked:
                paper.add_source(p, ss.session, work)
            paper.store(p, "candidates.json", [w for w in candidates if w not in picked])
            st.rerun()
    st.subheader("٤. القراءة الآلية")
    most = st.number_input("كم ورقة الآن؟ (حصة Groq المجانية محدودة)", 1, 10, 3, key=f"{pid}-most")
    if st.button("استخلص من المصادر الجديدة"):
        if not api_key:
            st.error("أدخل مفتاح Groq أولاً.")
        else:
            problems = guide.read_new(p, ss.session, api_key, oa_key, most, st.progress(0.0).progress)
            for problem in problems:
                st.warning(problem)
            st.success("انتهى. اضغط «ناقش واقترح» ثانية ليستفيد الاقتراح من الأدلة.")
    st.download_button("نزّل المشروع كاملاً (zip)", guide.export(p), f"{pid}.zip")
