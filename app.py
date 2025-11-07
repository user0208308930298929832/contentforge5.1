
import os, io, base64
import streamlit as st
import pandas as pd
from datetime import date
from helpers import (
    extract_username, ig_autofetch, tiktok_autofetch,
    est_reach_per_post, virality_score, tiktok_hashtag_miner,
    recommend_hashtags, gen_strategy, propose_slots, build_image_prompt
)
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

st.set_page_config(page_title='ContentForge v4.7 🍏', page_icon='🍏', layout='wide')
st.markdown(open('assets/apple.css').read(), unsafe_allow_html=True)

if 'posts' not in st.session_state: st.session_state['posts'] = []
if 'metrics' not in st.session_state: st.session_state['metrics'] = {'followers':1000,'engagement':3.5,'reach':1500}
if 'schedule' not in st.session_state: st.session_state['schedule'] = {d:[] for d in ['Segunda','Terça','Quarta','Quinta','Sexta','Sábado','Domingo']}
if 'daily_images' not in st.session_state: st.session_state['daily_images'] = {'count':0,'date':str(date.today())}
if 'mined_ht' not in st.session_state: st.session_state['mined_ht'] = []
if 'images_cache' not in st.session_state: st.session_state['images_cache'] = {}
if st.session_state['daily_images']['date'] != str(date.today()):
    st.session_state['daily_images'] = {'count':0,'date':str(date.today())}

st.title('ContentForge v4.7 🍏')
st.caption('Apple Ultra • Conteúdo IA • Estratégia • Scheduling Pro • Hashtag Genius • Imagens IA (512×512) • Calendário')

with st.sidebar:
    st.header("🪪 Marca")
    brand = st.text_input("Nome da marca", value="Print Nest")
    nicho = st.selectbox("Nicho/Tema", ["moda sustentável","fitness","cafés","cosmética"], index=0)
    estilo = st.selectbox("Estilo visual", ["minimal","luxury","tech","corporate"], index=0)
    tom = st.selectbox("Tom de voz", ["casual","motivacional","formal","premium"], index=0)
    objetivo = st.selectbox("Objetivo principal", ["atrair","vender","educar","inspirar"], index=1)
    idioma = st.selectbox("Idioma", ["pt-PT","pt-BR","en"], index=0)

    st.markdown("### 📎 Perfil (IG/TikTok)")
    perfil = st.text_input("URL ou @username", value="")
    colA, colB = st.columns(2)
    if colA.button("🔍 Extrair métricas", use_container_width=True):
        u = extract_username(perfil)
        data = ig_autofetch(u) or tiktok_autofetch(u)
        if data and data.get('followers'):
            flw = int(data['followers'])
            er = float(st.session_state['metrics'].get('engagement',3.5))
            st.session_state['metrics'].update({'followers': flw, 'reach': est_reach_per_post(flw, er)})
            st.success(f"@{u} • seguidores: {flw:,}".replace(",","."))
        else:
            st.warning("Não consegui obter métricas públicas. Preenche manualmente abaixo.")
    if colB.button("↺ Limpar métricas", use_container_width=True):
        st.session_state['metrics'] = {'followers':1000,'engagement':3.5,'reach':1500}

    st.markdown("### 📊 Métricas da conta")
    m = st.session_state['metrics']
    m['followers']  = st.number_input("Seguidores", value=int(m['followers']), step=100)
    m['engagement'] = st.number_input("Engajamento (%)", value=float(m['engagement']), step=0.1, format="%.2f")
    m['reach']      = st.number_input("Alcance por post (estimado)", value=int(m['reach']), step=50)
    st.session_state['metrics'] = m

tabs = st.tabs(["🧠 Conteúdo IA","🧭 Estratégia & Automação","🖼️ Imagens IA","📅 Calendário","📈 Performance"])

with tabs[0]:
    st.subheader("Geração de conteúdo otimizado")
    col1, col2, col3 = st.columns([2,1,1])
    with col1:
        platforms = st.multiselect("Plataformas", ["instagram","tiktok","shorts"], default=["instagram","tiktok"])
    with col2:
        n_ideas = st.slider("Ideias por plataforma", 1, 10, 3)
    with col3:
        st.checkbox("Ativar A/B tester", key="ab_on", value=True)

    st.markdown("#### 🔬 TikTok Hashtag Miner")
    c1, c2 = st.columns([3,2])
    with c1:
        ht_topic = st.text_input("Tópico/chave (TikTok)", value=nicho)
    with c2:
        brand_style = st.text_input("Estilo (influencia a hashtag)", value=estilo)
    if st.button("Gerar hashtags"):
        mined = tiktok_hashtag_miner(ht_topic, brand_style)
        st.session_state['mined_ht'] = mined
        if mined:
            df = pd.DataFrame(mined)
            recs = recommend_hashtags(mined, k=4)
            st.success("Nossa recomendação ⭐: " + ", ".join(f"#{r}" for r in recs))
            df["recomendado"] = df["tag"].apply(lambda t: "⭐" if t in recs else "")
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("Sem resultados (tenta outro tópico).")

    st.divider()
    if st.button("⚡ Gerar conteúdo"):
        generated = []
        base_caption = f"Ideia para {nicho} — {objetivo} — tom {tom}"
        default_tags = st.session_state.get('mined_ht') or []
        top_tags = recommend_hashtags(default_tags, k=4) if default_tags else []
        tag_str = " ".join(f"#{t}" for t in top_tags) if top_tags else f"#{nicho.split()[0]} #foryou #tendencias"
        for p in platforms:
            for i in range(n_ideas):
                cap = f"{base_caption} | var {i+1}. Dica prática para iniciantes."
                generated.append({'platform':p,'title':f"{p.title()} — Ideia {i+1}",'caption':cap,'hashtags':tag_str})
        st.session_state['posts'] = generated
        st.success("Conteúdo gerado.")

    posts = st.session_state['posts']
    if posts:
        st.markdown("#### Resultados")
        m = st.session_state['metrics']
        for idx, s in enumerate(posts, 1):
            score = virality_score(s.get('caption',''), s.get('hashtags',''), float(m['engagement']))
            delta_eng = round(score*3.5, 1)
            est_reach = int(int(m['reach']) * (1 + (score-5)/20))
            k1,k2,k3,k4 = st.columns([1,1,1,1])
            k1.metric("Virality", f"{score}/10")
            k2.metric("+Engajamento", f"~{delta_eng}%")
            k3.metric("Alcance previsto", f"{est_reach:,}".replace(",","."))
            with k4:
                day = st.selectbox(f"Dia para agendar #{idx}", ["—","Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"], key=f"sel_day_{idx}")
                if st.button("📅 Agendar", key=f"add_{idx}"):
                    if day != "—":
                        if len(st.session_state['schedule'][day]) >= 2:
                            st.warning(f"Limite diário atingido ({day}).")
                        else:
                            item = {**s, "id": f"post_{idx}", "kpi":{"virality":score,"uplift":delta_eng,"reach":est_reach}}
                            st.session_state['schedule'][day].append(item)
                            st.success(f"Agendado em {day}.")

            st.markdown(f"**{idx}. {s.get('platform','').title()} — {s.get('title','Ideia')}**")
            st.write(s.get('caption',''))
            if s.get('hashtags'): st.caption("`" + s['hashtags'] + "`")
            if st.session_state.get('ab_on'):
                with st.expander("A/B Tester"):
                    varA = s['caption'] + " 👉 Descobre mais!"
                    varB = s['caption'] + " ✨ Junta-te a nós!"
                    cA, cB = st.columns(2)
                    scoreA = virality_score(varA, s.get('hashtags',''), float(m['engagement']))
                    scoreB = virality_score(varB, s.get('hashtags',''), float(m['engagement']))
                    with cA:
                        st.metric("Virality A", f"{scoreA}/10")
                        st.text_area("Legenda A", varA, height=120, key=f"abA_{idx}")
                    with cB:
                        st.metric("Virality B", f"{scoreB}/10")
                        st.text_area("Legenda B", varB, height=120, key=f"abB_{idx}")
                    win = st.radio("Vencedora", ["A","B"], horizontal=True, key=f"win_{idx}")
                    if st.button("Aplicar vencedora", key=f"apply_{idx}"):
                        chosen = st.session_state[f"abA_{idx}"] if win=="A" else st.session_state[f"abB_{idx}"]
                        st.session_state['posts'][idx-1]['caption'] = chosen
                        st.success("Vencedora aplicada.")
        st.divider()

with tabs[1]:
    st.subheader("🧠 Estratégia IA (7 dias)")
    m = st.session_state['metrics']
    plan = gen_strategy(nicho, objetivo, tom, m['followers'], m['engagement'])
    c1, c2 = st.columns([2,1])
    with c1:
        for it in plan:
            st.markdown(f"**{it['day']} — {it['theme']}**")
            st.write(it['idea'])
            st.caption("CTA: " + it['cta'])
            if st.button(f"Adicionar {it['day']} ao calendário", key=f"pl_{it['day']}"):
                day = it['day']
                if len(st.session_state['schedule'][day]) >= 2:
                    st.warning(f"Limite diário atingido ({day}).")
                else:
                    st.session_state['schedule'][day].append({"platform":"instagram","title":it['theme'],"caption":it['idea'],"hashtags":"","id": f"plan_{it['day']}"})
                    st.success(f"Adicionado a {day}.")
    with c2:
        st.markdown("### 📅 Proposta de horários")
        slots = propose_slots(m['engagement'])
        for d, times in slots.items():
            st.write(f"**{d}**: " + ", ".join(times))
        st.caption("Baseado na tua taxa de engajamento atual.")

with tabs[2]:
    st.subheader("🖼️ Criador de Imagens IA (512×512) — custo otimizado")
    col1, col2, col3 = st.columns([1.5,1,1])
    tipo = col1.selectbox("Tipo", ["post","thumbnail","banner","mockup"], index=0)
    estilo_v = col2.selectbox("Estilo", ["minimal","luxury","tech","corporate"], index=0)
    size = col3.selectbox("Resolução", ["512x512","768x512"], index=0)
    desc = st.text_area("Descrição", value=f"{nicho} no estilo {estilo_v}, fundo limpo e luz natural", height=80)

    st.info(f"📷 Limite diário: {st.session_state['daily_images']['count']}/3 imagens hoje.")
    cli = OpenAI(api_key=os.getenv("OPENAI_API_KEY")) if OpenAI and os.getenv("OPENAI_API_KEY") else None

    def can_generate():
        if st.session_state['daily_images']['count'] >= 3:
            st.warning("⚠️ Limite diário atingido. Volta amanhã.")
            return False
        return True

    def generate_image(prompt:str, size:str):
        key = f"{prompt}|{size}"
        if key in st.session_state['images_cache']:
            return st.session_state['images_cache'][key]
        if not cli:
            return None
        img = cli.images.generate(model="gpt-image-1", prompt=prompt, size=size, n=1)
        b64 = img.data[0].b64_json
        st.session_state['images_cache'][key] = b64
        st.session_state['daily_images']['count'] += 1
        return b64

    if st.button("Gerar imagem IA"):
        if can_generate():
            prompt = build_image_prompt(tipo, desc, estilo_v)
            b64 = generate_image(prompt, size)
            if b64:
                st.success("Imagem gerada com sucesso.")
                st.image(io.BytesIO(base64.b64decode(b64)), use_column_width=False, caption=prompt)
            else:
                st.info("Sem API Key: adiciona OPENAI_API_KEY nos Secrets para gerar imagens.")

    if st.button("Gerar variação"):
        if can_generate():
            prompt = build_image_prompt(tipo, desc + " variação leve, novo enquadramento", estilo_v)
            b64 = generate_image(prompt, size)
            if b64:
                st.image(io.BytesIO(base64.b64decode(b64)), use_column_width=False, caption="Variação")
            else:
                st.info("Sem API Key disponível.")

with tabs[3]:
    st.subheader("📅 Calendário (máx 2 tarefas/dia) — clica para ver detalhes")
    days = ["Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"]
    cols = st.columns(7)
    for i, day in enumerate(days):
        with cols[i]:
            st.markdown(f"**{day}**")
            items = st.session_state['schedule'][day]
            if not items:
                st.caption("— livre —")
            else:
                for ix, e in enumerate(items):
                    label = f"{e.get('platform','').title()} · {e.get('title','Post')}"
                    with st.expander(label, expanded=False):
                        st.write("**Legenda**")
                        st.write(e.get("caption",""))
                        if e.get("hashtags"):
                            st.caption("Hashtags: " + e["hashtags"])
                        kpi = e.get("kpi")
                        if kpi:
                            c1,c2,c3 = st.columns(3)
                            c1.metric("Virality", f"{kpi.get('virality',0)}/10")
                            c2.metric("+Engajamento", f"~{kpi.get('uplift',0)}%")
                            c3.metric("Alcance", f"{kpi.get('reach',0):,}".replace(",","."))
                        if st.button("Remover", key=f"rm_{day}_{ix}"):
                            st.session_state['schedule'][day].pop(ix)
                            st.experimental_rerun()

with tabs[4]:
    st.subheader("📈 Previsão de performance")
    m = st.session_state['metrics']
    posts = st.session_state['posts'] or []
    base_er = float(m['engagement'])
    base_reach = int(m['reach'])
    if posts:
        scores = [virality_score(p.get('caption',''), p.get('hashtags',''), base_er) for p in posts]
        avg = sum(scores)/len(scores)
    else:
        avg = 6.2
    uplift_pct = round((avg - 5.0) * 4, 1)
    er_prev = round(base_er * (1 + uplift_pct/100), 2)
    reach_prev = int(base_reach * (1 + uplift_pct/100))

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("ER atual", f"{base_er}%")
    c2.metric("ER previsto", f"{er_prev}%")
    c3.metric("Alcance/post", f"{base_reach:,}".replace(",","."))
    c4.metric("Alcance c/ IA", f"{reach_prev:,}".replace(",","."))
    c5.metric("Uplift estimado", f"+{uplift_pct}%")

st.markdown("---")
st.caption("© 2025 ContentForge v4.7 • Apple Visual Pro • Streamlit-only (sem BD).")
