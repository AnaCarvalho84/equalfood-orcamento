# 🍎 Equal Food — Gerador de Propostas

App Streamlit para geração de propostas PDF de cabazes de fruta.

---

## 📁 Estrutura de ficheiros

```
equalfood_orcamentos/
├── app.py                  ← App principal
├── requirements.txt        ← Dependências
├── logo_equalfood.png      ← Logo Equal Food (adiciona tu)
└── README.md
```

---

## 🚀 Como colocar online (Streamlit Cloud) — passo a passo

### 1. Cria uma conta GitHub
- Vai a https://github.com e cria conta (se ainda não tens)

### 2. Cria um repositório novo
- Clica em "New repository"
- Nome sugerido: `equalfood-orcamentos`
- Deixa como **Public**
- Clica "Create repository"

### 3. Faz upload dos ficheiros
- Na página do repositório, clica "Add file" → "Upload files"
- Faz upload de:
  - `app.py`
  - `requirements.txt`
  - `logo_equalfood.png`  ← importante!
- Clica "Commit changes"

### 4. Liga ao Streamlit Cloud
- Vai a https://streamlit.io/cloud
- Faz login com a conta GitHub
- Clica "New app"
- Selecciona o teu repositório `equalfood-orcamentos`
- Branch: `main`
- Main file path: `app.py`
- Clica "Deploy!"

### 5. Aguarda o deploy
- Demora ~2 minutos na primeira vez
- Recebes um link do tipo: `https://equalfood-orcamentos.streamlit.app`
- Partilha esse link com quem precisar!

---

## 🔄 Como actualizar a app

Sempre que quiseres mudar algo:
1. Edita o `app.py` localmente
2. Vai ao repositório GitHub → "Add file" → "Upload files"
3. Faz upload do `app.py` actualizado
4. A app actualiza automaticamente em ~1 minuto

---

## 💡 Notas

- O logo EqualFood (`logo_equalfood.png`) deve estar na raiz do repositório
- O logo do cliente é feito upload no momento, não fica guardado
- O PDF é gerado e descarregado directamente no browser
- A app é gratuita no Streamlit Cloud (até 3 apps públicas)
