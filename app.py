import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas as pdfcanvas
from PIL import Image as PILImage
from pathlib import Path
import datetime
import io
import os

# ════════════════════════════════════════════
# CONFIGURAÇÃO DA PÁGINA
# ════════════════════════════════════════════
st.set_page_config(
    page_title="Equal Food — Gerador de Propostas",
    page_icon="🍎",
    layout="centered"
)

# ── CSS personalizado ──
st.markdown("""
<style>
    .main { max-width: 750px; }
    .stApp { background-color: #FAFAF8; }
    h1 { color: #4A7C4E; }
    h3 { color: #4A7C4E; margin-top: 1.5rem; }
    .section-box {
        background: #F7F5F0;
        border-left: 4px solid #75A778;
        padding: 1rem 1.2rem;
        border-radius: 6px;
        margin-bottom: 1rem;
    }
    .preview-box {
        background: #EAF4EA;
        border: 1px solid #75A778;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        font-family: monospace;
        font-size: 0.9rem;
    }
    .stButton > button {
        background-color: #75A778;
        color: white;
        border: none;
        border-radius: 6px;
        font-weight: bold;
        font-size: 1rem;
        padding: 0.6rem 2rem;
    }
    .stButton > button:hover {
        background-color: #4A7C4E;
    }
    div[data-testid="stCheckbox"] label { font-size: 0.95rem; }
</style>
""", unsafe_allow_html=True)

# ════════════════════════════════════════════
# CONSTANTES
# ════════════════════════════════════════════
W, H = A4

GREEN       = colors.HexColor("#75A778")
GREEN_DARK  = colors.HexColor("#4A7C4E")
GREEN_LIGHT = colors.HexColor("#D6E8D7")
BLACK       = colors.HexColor("#1A1A1A")
WHITE       = colors.white
CREAM       = colors.HexColor("#F7F5F0")
GREY        = colors.HexColor("#767676")
GREY_LIGHT  = colors.HexColor("#E8E8E8")

PRICE_FRUITS     = 14.10
PRICE_MINIFRUITS = 11.00

CATALOGO = [
    {"id": "fruits_generic",    "nome": "Fruits",             "familia": "fruits", "pecas": 40, "preco": 14.10},
    {"id": "fruits_banana",     "nome": "Fruits Banana",      "familia": "fruits", "pecas": 40, "preco": 14.10},
    {"id": "fruits_maca",       "nome": "Fruits Maçã",        "familia": "fruits", "pecas": 40, "preco": 14.10},
    {"id": "fruits_clementina", "nome": "Fruits Clementina",  "familia": "fruits", "pecas": 40, "preco": 14.10},
    {"id": "mini_generic",      "nome": "Mini-Fruits",        "familia": "mini",   "pecas": 20, "preco": 11.00},
    {"id": "mini_banana",       "nome": "Mini-Fruits Banana", "familia": "mini",   "pecas": 20, "preco": 11.00},
    {"id": "mini_pera",         "nome": "Mini-Fruits Pera",   "familia": "mini",   "pecas": 20, "preco": 11.00},
    {"id": "mini_maca",         "nome": "Mini-Fruits Maçã",   "familia": "mini",   "pecas": 20, "preco": 11.00},
]
CATALOGO_BY_ID = {c["id"]: c for c in CATALOGO}

DIAS_OPCOES = [
    ("De Segunda a Sexta-feira", "semana"),
    ("Segunda-feira",            "segunda"),
    ("Terça-feira",              "terca"),
    ("Quarta-feira",             "quarta"),
    ("Quinta-feira",             "quinta"),
    ("Sexta-feira",              "sexta"),
    ("A definir com o cliente",  "definir"),
]
DIAS_LABEL_MAP = {valor: label for label, valor in DIAS_OPCOES}


# ════════════════════════════════════════════
# HELPERS PDF
# ════════════════════════════════════════════
def draw_line(c, x, y, w, color=None, thickness=0.5):
    c.setStrokeColor(color or GREY_LIGHT)
    c.setLineWidth(thickness)
    c.line(x, y, x + w, y)

def section_label(c, x, y, text):
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 7)
    c.drawString(x, y, text)

def wrap_text(c, x, y, text, font="Helvetica", size=9, max_w=None, color=None, leading=13):
    max_w = max_w or (W - x - 30)
    c.setFillColor(color or GREY)
    c.setFont(font, size)
    words = text.split()
    line, lines_out = "", []
    for w_ in words:
        test = (line + " " + w_).strip()
        if c.stringWidth(test, font, size) < max_w:
            line = test
        else:
            lines_out.append(line); line = w_
    lines_out.append(line)
    for i, l in enumerate(lines_out):
        c.drawString(x, y - i * leading, l)
    return y - (len(lines_out) - 1) * leading

def shaded_box(c, x, y, w, h, fill, stroke_color=None):
    c.setFillColor(fill)
    if stroke_color:
        c.setStrokeColor(stroke_color); c.setLineWidth(0.5)
        c.rect(x, y, w, h, fill=1, stroke=1)
    else:
        c.rect(x, y, w, h, fill=1, stroke=0)


# ════════════════════════════════════════════
# LÓGICA DE CABAZES
# ════════════════════════════════════════════
def distribuir_por_tipos(n_fruits, n_mini, tipos_ids):
    tipos_fruits = [CATALOGO_BY_ID[i] for i in tipos_ids if CATALOGO_BY_ID[i]["familia"] == "fruits"]
    tipos_mini   = [CATALOGO_BY_ID[i] for i in tipos_ids if CATALOGO_BY_ID[i]["familia"] == "mini"]

    def distribuir(n_total, tipos):
        if not tipos or n_total == 0:
            return []
        base, resto = divmod(n_total, len(tipos))
        return [(t["nome"], t["preco"], base + (1 if i < resto else 0))
                for i, t in enumerate(tipos) if base + (1 if i < resto else 0) > 0]

    return distribuir(n_fruits, tipos_fruits) + distribuir(n_mini, tipos_mini)


def calcular_cabazes(n, tipos_ids):
    n_fruits = n // 20
    sobra    = n % 20
    n_mini   = 1 if sobra >= 10 else 0
    if n_fruits == 0:
        n_mini = 1
    tem_fruits = any(CATALOGO_BY_ID[i]["familia"] == "fruits" for i in tipos_ids)
    tem_mini   = any(CATALOGO_BY_ID[i]["familia"] == "mini"   for i in tipos_ids)
    if not tem_fruits:
        n_mini += n_fruits; n_fruits = 0
    if not tem_mini:
        n_fruits += n_mini; n_mini = 0
    cabazes = distribuir_por_tipos(n_fruits, n_mini, tipos_ids)
    total   = sum(p * q for _, p, q in cabazes)
    return cabazes, total


def cabazes_manuais_por_tipo(qtds_por_tipo):
    cabazes = []
    for cid, qtd in qtds_por_tipo.items():
        if qtd > 0:
            t = CATALOGO_BY_ID[cid]
            cabazes.append((t["nome"], t["preco"], qtd))
    total = sum(p * q for _, p, q in cabazes)
    return cabazes, total


def cabazes_por_pecas(n_pecas, tipos_ids):
    if n_pecas <= 0:
        cabazes = distribuir_por_tipos(0, 1, tipos_ids) or [("Mini-Fruits", 11.00, 1)]
        return cabazes, 20, 11.00
    n_fruits = n_pecas // 40
    resto    = n_pecas % 40
    n_mini   = 0
    if resto == 0:
        pass
    elif resto <= 20:
        n_mini = 1
    else:
        n_fruits += 1
    if n_fruits == 0 and n_mini == 0:
        n_mini = 1
    tem_fruits = any(CATALOGO_BY_ID[i]["familia"] == "fruits" for i in tipos_ids)
    tem_mini   = any(CATALOGO_BY_ID[i]["familia"] == "mini"   for i in tipos_ids)
    if not tem_fruits:
        n_mini += n_fruits; n_fruits = 0
    if not tem_mini:
        n_fruits += n_mini; n_mini = 0
    cabazes     = distribuir_por_tipos(n_fruits, n_mini, tipos_ids)
    total       = sum(p * q for _, p, q in cabazes)
    pecas_reais = sum(q * (40 if "Mini" not in d else 20) for d, _, q in cabazes)
    return cabazes, pecas_reais, total


# ════════════════════════════════════════════
# GERADOR DE PDF (devolve bytes)
# ════════════════════════════════════════════
def gerar_pdf(cliente_nome, n_colab, cidade, referencia,
              logo_ef_bytes, logo_cl_bytes=None,
              modo="colab", qtds_por_tipo=None,
              n_pecas=0, dias_ids=None, tipos_ids=None):

    if tipos_ids    is None: tipos_ids    = ["fruits_generic"]
    if dias_ids     is None: dias_ids     = ["semana"]
    if qtds_por_tipo is None: qtds_por_tipo = {}

    # ── Dias de entrega ──
    if "semana" in dias_ids:
        dias_entrega = "Segunda a Sexta-feira (todos os dias úteis)"
    elif "definir" in dias_ids:
        dias_entrega = "A definir com o cliente"
    else:
        labels = [DIAS_LABEL_MAP[d] for d in dias_ids if d in DIAS_LABEL_MAP]
        dias_entrega = ", ".join(labels) if labels else "A definir com o cliente"

    # ── Calcular cabazes ──
    if modo == "pecas":
        cabazes, pecas_reais, total = cabazes_por_pecas(n_pecas, tipos_ids)
        n_colab_display = None
        pecas_pedidas   = n_pecas
    elif modo == "manual":
        cabazes, total  = cabazes_manuais_por_tipo(qtds_por_tipo)
        n_colab_display = None
        pecas_pedidas   = None
        pecas_reais     = None
    else:
        cabazes, total  = calcular_cabazes(n_colab, tipos_ids)
        n_colab_display = n_colab
        pecas_pedidas   = None
        pecas_reais     = None

    mes_ano = datetime.date.today().strftime("%B %Y")

    # ── Guardar logos em ficheiros temporários ──
    ef_path = "/tmp/logo_ef.png"
    with open(ef_path, "wb") as f:
        f.write(logo_ef_bytes)

    cl_path = None
    if logo_cl_bytes:
        cl_path = "/tmp/logo_cl.png"
        with open(cl_path, "wb") as f:
            f.write(logo_cl_bytes)

    # ── Criar PDF em memória ──
    buffer = io.BytesIO()
    c = pdfcanvas.Canvas(buffer, pagesize=A4)

    # Linha topo
    c.setStrokeColor(GREEN); c.setLineWidth(2.5); c.line(0, H-3, W, H-3)

    # Logo EqualFood
    ef_img   = PILImage.open(ef_path)
    ef_ratio = ef_img.size[0] / ef_img.size[1]
    ef_h     = 38
    c.drawImage(ef_path, 30, H-60, width=ef_h*ef_ratio, height=ef_h, mask="auto")

    # Logo cliente
    if cl_path and Path(cl_path).exists():
        cl_img   = PILImage.open(cl_path)
        cl_ratio = cl_img.size[0] / cl_img.size[1]
        cl_h     = 28
        cl_w     = cl_h * cl_ratio
        c.drawImage(cl_path, W-30-cl_w, H-54, width=cl_w, height=cl_h, mask="auto")

    # Título
    c.setFillColor(BLACK); c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(W/2, H-38, "PROPOSTA DE ORÇAMENTO")
    c.setFillColor(GREY); c.setFont("Helvetica", 8)
    c.drawCentredString(W/2, H-52, f"Ref: {referencia}  ·  {mes_ano}")
    draw_line(c, 30, H-68, W-60)

    # Proposta para
    y = H-86
    section_label(c, 30, y, "PROPOSTA PARA")
    c.setFillColor(BLACK); c.setFont("Helvetica-Bold", 13)
    c.drawString(30, y-14, cliente_nome)
    c.setFillColor(GREY); c.setFont("Helvetica", 9)
    c.drawString(30, y-26, "Cabazes de fruta para escritório")
    draw_line(c, 30, y-36, W-60)

    # Descrição
    y -= 52
    section_label(c, 30, y, "OS NOSSOS CABAZES")
    y -= 13
    final_y = wrap_text(c, 30, y,
        "Fruta de época, regional e sazonal — sempre com bananas (Açores/Madeira quando possível) "
        "e maçãs. Entre 4 a 6 variedades por cabaz, sem plástico e entregues diretamente no vosso escritório.",
        max_w=W-60)

    # Blocos visuais
    y = final_y - 18
    section_label(c, 30, y, "TIPOS DE CABAZ")
    draw_line(c, 30, y-6, W-60)
    y -= 18

    box_w = (W-70)/2; box_h = 62

    shaded_box(c, 30, y-box_h, box_w, box_h, CREAM, GREY_LIGHT)
    c.setFillColor(GREEN);   c.setFont("Helvetica-Bold", 11); c.drawString(38, y-15, "Mini-Fruits")
    c.setFillColor(BLACK);   c.setFont("Helvetica-Bold", 20); c.drawString(38, y-32, "20 peças")
    c.setFillColor(GREY);    c.setFont("Helvetica", 8);       c.drawString(38, y-44, "4 a 6 variedades de fruta da época")
    c.setFillColor(BLACK);   c.setFont("Helvetica-Bold", 12); c.drawString(38, y-57, f"{PRICE_MINIFRUITS:.2f} € + IVA".replace(".", ","))

    shaded_box(c, 40+box_w, y-box_h, box_w, box_h, GREEN)
    c.setFillColor(GREEN_LIGHT); c.setFont("Helvetica-Bold", 11); c.drawString(48+box_w, y-15, "Fruits")
    c.setFillColor(WHITE);       c.setFont("Helvetica-Bold", 20); c.drawString(48+box_w, y-32, "40 peças")
    c.setFillColor(GREEN_LIGHT); c.setFont("Helvetica", 8);       c.drawString(48+box_w, y-44, "4 a 6 variedades de fruta da época")
    c.setFillColor(WHITE);       c.setFont("Helvetica-Bold", 12); c.drawString(48+box_w, y-57, f"{PRICE_FRUITS:.2f} € + IVA".replace(".", ","))

    # Tabela estimativa
    y -= box_h + 20
    section_label(c, 30, y, "ESTIMATIVA PARA A VOSSA EQUIPA")
    draw_line(c, 30, y-6, W-60)
    y -= 14

    c.setFillColor(GREY); c.setFont("Helvetica-Oblique", 8)
    if n_colab_display:
        c.drawString(30, y, f"Com base em {n_colab_display} colaboradores e média de 2 peças/dia por pessoa (5 dias/semana):")
    elif modo == "pecas":
        aviso = f" (arredondado de {pecas_pedidas} para {pecas_reais} peças)" if pecas_reais != pecas_pedidas else ""
        c.drawString(30, y, f"Com base em {pecas_pedidas} peças solicitadas{aviso}:")
    else:
        pecas_total = sum(q * (40 if "Mini" not in d else 20) for d, _, q in cabazes)
        c.drawString(30, y, f"Composição selecionada manualmente — {pecas_total} peças/semana:")
    y -= 16

    col_x   = [30, 200, 340, 440]
    headers = ["Composição semanal", "Peças/semana", "Preço/cabaz", "Total/semana"]
    shaded_box(c, 30, y-14, W-60, 16, GREEN)
    for i, h in enumerate(headers):
        c.setFillColor(WHITE); c.setFont("Helvetica-Bold", 7.5); c.drawString(col_x[i]+4, y-10, h)

    for j, (desc, preco, qtd) in enumerate(cabazes):
        ry = y - 14 - (j+1)*17
        if j % 2 == 0:
            shaded_box(c, 30, ry, W-60, 17, CREAM)
        pecas_cab = qtd * (40 if "Mini" not in desc else 20)
        c.setFillColor(BLACK);      c.setFont("Helvetica", 8.5)
        c.drawString(col_x[0]+4, ry+5, f"{qtd} × {desc}")
        c.drawString(col_x[1]+4, ry+5, f"{pecas_cab} peças")
        c.drawString(col_x[2]+4, ry+5, f"{preco:.2f} € + IVA".replace(".", ","))
        c.setFillColor(GREEN_DARK); c.setFont("Helvetica-Bold", 8.5)
        c.drawString(col_x[3]+4, ry+5, f"{(preco*qtd):.2f} € + IVA".replace(".", ","))

    n_rows = len(cabazes)
    ty = y - 14 - (n_rows+1)*17
    shaded_box(c, 30, ty, W-60, 17, GREEN_LIGHT)
    c.setFillColor(GREEN_DARK); c.setFont("Helvetica-Bold", 9)
    c.drawString(col_x[0]+4, ty+5, "TOTAL SEMANAL ESTIMADO")
    c.drawString(col_x[3]+4, ty+5, f"{total:.2f} € + IVA".replace(".", ","))

    y = ty - 10
    c.setFillColor(GREY); c.setFont("Helvetica-Oblique", 7.5)
    c.drawString(30, y, "* Preços incluem transporte. Valores sem IVA.")

    # Logística
    y -= 22
    section_label(c, 30, y, "LOGÍSTICA")
    draw_line(c, 30, y-6, W-60)
    y -= 16

    col_w3    = (W-60)/3
    logistica = [
        ("DIAS DE ENTREGA",    dias_entrega),
        ("EMBALAGEM",          "Cabaz reutilizável.\nProcedemos à recolha do mesmo."),
        ("TRABALHAM CONNOSCO", "Deloitte, Ageas, Crédito Agrícola,\nCTT e +10 coworkings."),
    ]
    for i, (lbl, val) in enumerate(logistica):
        cx = 30 + i*col_w3
        section_label(c, cx, y, lbl)
        c.setFillColor(BLACK); c.setFont("Helvetica-Bold", 8)
        for j, line in enumerate(val.split("\n")):
            c.drawString(cx, y-13-j*12, line)

    # Pagamento
    y -= 52
    section_label(c, 30, y, "CONDIÇÕES DE PAGAMENTO")
    draw_line(c, 30, y-6, W-60)
    y -= 16
    c.setFillColor(BLACK); c.setFont("Helvetica-Bold", 12)
    c.drawString(30, y, "Pagamento a 14 dias.")
    y -= 13
    c.setFillColor(GREY); c.setFont("Helvetica-Oblique", 7.5)
    c.drawString(30, y, "* As condições podem ser revistas mediante acordo de ambas as partes.")

    # Rodapé
    draw_line(c, 30, 36, W-60)
    c.setFillColor(GREY); c.setFont("Helvetica", 8)
    c.drawString(30, 22, "Ana Carvalho  ·  clientes@equalfood.co  ·  932 421 157  ·  www.equalfood.co")
    c.setStrokeColor(GREEN); c.setLineWidth(2.5); c.line(0, 3, W, 3)

    c.save()
    buffer.seek(0)
    return buffer.read()


# ════════════════════════════════════════════
# INTERFACE STREAMLIT
# ════════════════════════════════════════════

st.markdown("# 🍎 Equal Food — Gerador de Propostas")
st.markdown("---")

# ── Logo EqualFood obrigatório ──
logo_ef_bytes = None
LOGO_EF_PATH = Path("logo_equalfood.png")
if LOGO_EF_PATH.exists():
    logo_ef_bytes = LOGO_EF_PATH.read_bytes()
else:
    st.warning("⚠️ Logo EqualFood não encontrado. Faz upload abaixo (só é necessário uma vez).")
    uploaded_ef = st.file_uploader("Logo EqualFood (PNG/JPG)", type=["png", "jpg", "jpeg"], key="ef_logo")
    if uploaded_ef:
        logo_ef_bytes = uploaded_ef.read()
        with open("logo_equalfood.png", "wb") as f:
            f.write(logo_ef_bytes)
        st.success("✅ Logo guardado!")

if not logo_ef_bytes:
    st.stop()

# ════════════════
# SECÇÃO 1 — Dados do cliente
# ════════════════
st.markdown("### 📋 Dados do cliente")
col1, col2 = st.columns(2)
with col1:
    cliente_nome = st.text_input("Nome da empresa", value="Nome da Empresa")
    cidade       = st.selectbox("Cidade", ["Lisboa", "Porto"])
with col2:
    cliente_email = st.text_input("Email", value="email@empresa.pt")
    referencia    = st.text_input("Referência", value="EF-EMP-2026-001")

logo_cl_bytes = None
uploaded_cl = st.file_uploader("Logo do cliente (opcional — PNG/JPG)", type=["png", "jpg", "jpeg"], key="cl_logo")
if uploaded_cl:
    logo_cl_bytes = uploaded_cl.read()
    st.image(uploaded_cl, width=120, caption="Logo carregado")

st.markdown("---")

# ════════════════
# SECÇÃO 2 — Dias de entrega
# ════════════════
st.markdown("### 📅 Dias de entrega")
dias_ids = []
cols_dias = st.columns(2)
for i, (label, valor) in enumerate(DIAS_OPCOES):
    default = (valor == "semana")
    checked = cols_dias[i % 2].checkbox(label, value=default, key=f"dia_{valor}")
    if checked:
        dias_ids.append(valor)

st.markdown("---")

# ════════════════
# SECÇÃO 3 — Modo de composição
# ════════════════
st.markdown("### 🧺 Modo de composição")
modo = st.radio(
    "",
    options=["colab", "manual", "pecas"],
    format_func=lambda x: {
        "colab":  "🧑‍🤝‍🧑 Por colaboradores",
        "manual": "🧺 Por tipo de cabaz",
        "pecas":  "🍎 Por nº de peças"
    }[x],
    horizontal=True
)

n_colab = 25
n_pecas = 40
if modo == "colab":
    n_colab = st.number_input("Nº de colaboradores", min_value=1, value=25, step=1)
elif modo == "pecas":
    n_pecas = st.number_input("Nº de peças", min_value=1, value=40, step=1)

st.markdown("---")

# ════════════════
# SECÇÃO 4 — Tipos de cabaz
# ════════════════
st.markdown("### 🍊 Tipos de cabaz a incluir")

tipos_ids    = []
qtds_por_tipo = {}

st.markdown("**🍎 Fruits — 40 peças — 14,10 €**")
fruits_items = [c for c in CATALOGO if c["familia"] == "fruits"]
for item in fruits_items:
    col_cb, col_qtd = st.columns([3, 1])
    checked = col_cb.checkbox(item["nome"], value=(item["id"] == "fruits_generic"), key=f"cb_{item['id']}")
    if checked:
        tipos_ids.append(item["id"])
        if modo == "manual":
            qtd = col_qtd.number_input("Qtd", min_value=1, value=1, step=1, key=f"qtd_{item['id']}", label_visibility="collapsed")
            qtds_por_tipo[item["id"]] = qtd

st.markdown("**🍊 Mini-Fruits — 20 peças — 11,00 €**")
mini_items = [c for c in CATALOGO if c["familia"] == "mini"]
for item in mini_items:
    col_cb, col_qtd = st.columns([3, 1])
    checked = col_cb.checkbox(item["nome"], value=False, key=f"cb_{item['id']}")
    if checked:
        tipos_ids.append(item["id"])
        if modo == "manual":
            qtd = col_qtd.number_input("Qtd", min_value=1, value=1, step=1, key=f"qtd_{item['id']}", label_visibility="collapsed")
            qtds_por_tipo[item["id"]] = qtd

st.markdown("---")

# ════════════════
# PREVIEW
# ════════════════
st.markdown("### 📊 Pré-visualização")

erros = []
if not tipos_ids:
    erros.append("⚠️ Selecciona pelo menos um tipo de cabaz.")
if not dias_ids:
    erros.append("⚠️ Selecciona pelo menos um dia de entrega.")

if erros:
    for e in erros:
        st.warning(e)
else:
    if modo == "colab":
        cabazes, total = calcular_cabazes(n_colab, tipos_ids)
        st.info(f"Estimativa para **{n_colab} colaboradores**:")
    elif modo == "manual":
        cabazes, total = cabazes_manuais_por_tipo(qtds_por_tipo)
        st.info("Composição manual seleccionada:")
    else:
        cabazes, pecas_reais, total = cabazes_por_pecas(n_pecas, tipos_ids)
        arr = f" → arredondado para {pecas_reais} peças" if pecas_reais != n_pecas else ""
        st.info(f"Para **{n_pecas} peças** solicitadas{arr}:")

    if cabazes:
        linhas = ""
        for desc, preco, qtd in cabazes:
            pecas_cab = qtd * (40 if "Mini" not in desc else 20)
            linhas += f"   {qtd} × {desc} ({pecas_cab} peças)  →  {preco*qtd:.2f} € + IVA\n"
        linhas += f"   {'─'*44}\n"
        linhas += f"   Total/semana: {total:.2f} € + IVA\n"

        if "semana" in dias_ids:
            dias_str = "Segunda a Sexta-feira (todos os dias úteis)"
        elif "definir" in dias_ids:
            dias_str = "A definir com o cliente"
        else:
            dias_str = ", ".join(DIAS_LABEL_MAP[d] for d in dias_ids if d in DIAS_LABEL_MAP)
        linhas += f"   📅 Entrega: {dias_str}"

        st.code(linhas, language=None)
    else:
        st.warning("⚠️ Sem cabazes para mostrar. Verifica a seleção.")

st.markdown("---")

# ════════════════
# BOTÃO GERAR PDF
# ════════════════
if st.button("🍎 Gerar e Descarregar PDF", disabled=bool(erros)):
    if modo == "manual" and not any(q > 0 for q in qtds_por_tipo.values()):
        st.error("⚠️ Selecciona pelo menos 1 cabaz antes de gerar.")
    else:
        with st.spinner("A gerar PDF..."):
            pdf_bytes = gerar_pdf(
                cliente_nome  = cliente_nome,
                n_colab       = n_colab,
                cidade        = cidade,
                referencia    = referencia,
                logo_ef_bytes = logo_ef_bytes,
                logo_cl_bytes = logo_cl_bytes,
                modo          = modo,
                qtds_por_tipo = qtds_por_tipo,
                n_pecas       = n_pecas,
                dias_ids      = dias_ids,
                tipos_ids     = tipos_ids,
            )
        nome_ficheiro = f"proposta_{cliente_nome.lower().replace(' ', '_')}_{referencia}.pdf"
        st.success("✅ PDF gerado com sucesso!")
        st.download_button(
            label     = "⬇️ Descarregar PDF",
            data      = pdf_bytes,
            file_name = nome_ficheiro,
            mime      = "application/pdf"
        )
