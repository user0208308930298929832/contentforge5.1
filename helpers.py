
import re, requests, os, json, random
from datetime import date
from typing import List, Dict, Any, Optional

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

def extract_username(url_or_handle: str) -> str:
    s = (url_or_handle or '').strip().replace('@', '')
    if '://' in s:
        s = s.split('://', 1)[1]
    s = s.replace('www.', '')
    s = (s.replace('instagram.com/', '').replace('tiktok.com/@', '').split('/')[0])
    return s

def ig_autofetch(username: str):
    if not username: return None
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        url = f'https://www.instagram.com/{username}/?__a=1&__d=dis'
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200: return None
        data = r.json()
        user = data.get('graphql', {}).get('user', {})
        if not user: return None
        followers = user.get('edge_followed_by', {}).get('count', 0)
        posts = user.get('edge_owner_to_timeline_media', {}).get('count', 0)
        return {'followers': int(followers), 'posts': int(posts)}
    except Exception:
        return None

def tiktok_autofetch(username: str):
    if not username: return None
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        url = f'https://www.tiktok.com/@{username}'
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code != 200: return None
        m = re.search(r'"followerCount"\s*:\s*([0-9]+)', r.text)
        if not m: return None
        followers = int(m.group(1))
        return {'followers': followers}
    except Exception:
        return None

def est_reach_per_post(followers: int, er: float) -> int:
    base = 0.15 + (er / 200.0)
    return int(max(0, followers) * base)

def virality_score(caption: str, hashtags: str, base_er: float) -> float:
    bonus = 0.0
    if '?' in caption: bonus += 0.3
    if any(x in caption for x in ['👉','➡','👇']): bonus += 0.25
    if any(x in caption for x in ['🔥','⚡','✨','💥']): bonus += 0.2
    if len(caption) <= 220: bonus += 0.2
    niche_tags = sum(1 for t in hashtags.lower().split('#') if t.strip() and len(t.strip())<=15)
    bonus += min(0.3, niche_tags*0.03)
    bonus += random.uniform(-0.2, 0.2)
    return round(max(4.5, min(9.6, 5.2 + base_er/2 + bonus)), 2)

def _client() -> Optional['OpenAI']:
    if OpenAI is None: return None
    key = os.getenv('OPENAI_API_KEY')
    if not key: return None
    return OpenAI(api_key=key)

def tiktok_hashtag_miner(topic: str, brand_style: str='minimal') -> List[Dict[str, Any]]:
    if not topic: return []
    cli = _client()
    if not cli:
        base = ['foryou','fy','viral','trending','tiktokportugal','dicas','tutorial','pt']
        out = [{'tag': topic.replace(' ','').lower(), 'intent':'nicho','volume':'médio','ban':'baixo','note':'genérica do nicho'}]
        out += [{'tag': t, 'intent':'ampla','volume':'alto','ban':'baixo','note':'fallback'} for t in base]
        return out[:15]
    prompt = (
        "Lista JSON de 15 hashtags TikTok em pt-PT para o tópico: '"+topic+"'.\n"
        "Cada item: {\\\"tag\\\":\\\"sem#\\\",\\\"intent\\\":\\\"nicho|ampla|sazonal|cta\\\",\\\"volume\\\":\\\"baixo|médio|alto\\\",\\\"ban\\\":\\\"baixo|médio|alto\\\",\\\"note\\\":\\\"curta\\\"}.\n"
        "Sem # no início. mistura 6 nicho, 6 amplas, 2 sazonais, 1 CTA. Estilo: "+brand_style+"."
    )
    try:
        res = cli.responses.create(model=os.getenv('OPENAI_MODEL','gpt-4o-mini'), input=prompt, temperature=0.3)
        txt = res.output_text
        j = re.search(r'\\[.*\\]', txt, re.S)
        if not j: return []
        return json.loads(j.group(0))
    except Exception:
        return []

def recommend_hashtags(items: List[Dict[str,Any]], k:int=4) -> List[str]:
    scored = []
    for it in items:
        vol = {'baixo':0,'médio':1,'alto':2}.get((it.get('volume') or '').lower(),1)
        ban = {'alto':0,'médio':1,'baixo':2}.get((it.get('ban') or '').lower(),1)
        intent = 1 if (it.get('intent') in ['nicho','ampla']) else 0
        score = vol*2 + ban*2 + intent
        scored.append((score, it.get('tag','')))
    scored.sort(reverse=True)
    return [t for _,t in scored[:k]]

def gen_strategy(nicho:str, objetivo:str, tom:str, followers:int, er:float):
    base = [
        ("Segunda", "Educar", "Dica prática + carrossel curto"),
        ("Terça", "Bastidores", "Mostra o processo / making-of"),
        ("Quarta", "Prova Social", "Depoimento/resultado + CTA"),
        ("Quinta", "Dados/Infográfico", "3 factos rápidos + call-to-save"),
        ("Sexta", "Oferta/Promo", "Oferta limitada + urgência"),
        ("Sábado", "Trend leve", "Trend adaptada ao nicho"),
        ("Domingo", "Inspiração", "Mensagem/rotina + CTA suave"),
    ]
    plan = []
    for day, theme, idea in base:
        plan.append({
            "day": day,
            "theme": theme,
            "idea": f"{idea} · Nicho: {nicho} · Objetivo: {objetivo} · Tom: {tom}",
            "cta": "Comenta 'quero' para enviar o guia." if objetivo=='vender' else "Guarda para usar depois."
        })
    return plan

def propose_slots(er: float):
    prime = ["12:00","18:00","20:00"] if er>=3.5 else ["13:00","17:00","19:00"]
    return {"Segunda":[prime[0],prime[2]], "Quarta":[prime[1]], "Sexta":[prime[0],prime[2]]}

def build_image_prompt(tipo:str, descricao:str, estilo:str) -> str:
    presets = {
        "thumbnail": "close-up, fundo branco suave, luz lateral, estética Apple, sem texto, composição central",
        "post": "produto em foco, mesa branca, luz natural, espaço negativo, composição equilibrada, sem texto",
        "banner": "layout horizontal, minimalista, iluminação ambiente, textura realista, sem texto",
        "mockup": "em superfície branca, sombra suave, e-commerce clean, sem marca visível, sem texto",
    }
    base = presets.get(tipo, presets["post"])
    return f"Imagem para {tipo} sobre {descricao}. Estilo {estilo}. {base}."
