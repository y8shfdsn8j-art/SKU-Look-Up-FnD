import re
import pandas as pd
import streamlit as st

# ----------------------------
# "Native-ish" mobile UI setup
# ----------------------------
st.set_page_config(
    page_title="FnD SKU",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hide Streamlit chrome + add mobile-native styling
st.markdown("""
<style>
/* Hide Streamlit header/footer + menu */
header {visibility: hidden;}
footer {visibility: hidden;}
#MainMenu {visibility: hidden;}

/* App container spacing */
.block-container { padding: 0.75rem 0.9rem 2.5rem 0.9rem; max-width: 900px; }

/* Base typography */
html, body, [class*="css"] { font-size: 18px !important; }

/* Make inputs thumb-friendly */
.stTextInput input {
  min-height: 52px;
  font-size: 18px !important;
  border-radius: 14px;
}
.stButton button {
  min-height: 54px;
  font-size: 18px !important;
  border-radius: 14px;
  width: 100%;
}

/* Sticky search bar */
.sticky {
  position: sticky;
  top: 0;
  z-index: 999;
  background: var(--background-color);
  padding-top: 0.4rem;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid rgba(120,120,120,0.25);
}

/* Card styling */
.card {
  border: 1px solid rgba(120,120,120,0.25);
  border-radius: 16px;
  padding: 14px 14px 10px 14px;
  margin: 10px 0;
  background: rgba(255,255,255,0.02);
}
.card h4 { margin: 0 0 6px 0; font-size: 18px; }
.meta { opacity: 0.85; font-size: 16px; line-height: 1.25; }
.skus { display: flex; gap: 10px; margin-top: 10px; flex-wrap: wrap; }
.pill {
  border: 1px solid rgba(120,120,120,0.35);
  border-radius: 999px;
  padding: 8px 12px;
  font-size: 16px;
}
.pill b { font-weight: 700; }

/* Make dataframe look nicer if used */
.stDataFrame { border-radius: 16px; overflow: hidden; }

/* Reduce top whitespace on title */
h1 { margin: 0.2rem 0 0.2rem 0; }
</style>
""", unsafe_allow_html=True)

MASTER_CSV = "fnd_sku_master.csv"

@st.cache_data(show_spinner=False)
def load_master():
    df = pd.read_csv(MASTER_CSV, dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    return df

try:
    df = load_master()
except Exception:
    st.error("Missing **fnd_sku_master.csv**. Keep it in the same folder as this app.")
    st.stop()

# Detect columns (flexible)
col_item = next((c for c in df.columns if c.lower() in ["schluter item #","schluter item#","item #","item#","schluter item"] or "item" in c.lower()), None)
col_desc = next((c for c in df.columns if c.lower() in ["description","item description","product description","desc"] or "desc" in c.lower()), None)
col_stock = next((c for c in df.columns if "in-stock" in c.lower() or "instock" in c.lower() or ("stock" in c.lower() and "special" not in c.lower())), None)
col_spo = next((c for c in df.columns if "special" in c.lower() or "spo" in c.lower()), None)

def norm(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s

df["_item_norm"] = df[col_item].map(norm) if col_item else ""
df["_desc_norm"] = df[col_desc].map(norm) if col_desc else ""

# ----------------------------
# App Header
# ----------------------------
st.markdown("## 🔎 FnD SKU Lookup")
st.caption("Search → tap/copy → done. (Designed for phone use)")

# ----------------------------
# Sticky Search Bar
# ----------------------------
st.markdown('<div class="sticky">', unsafe_allow_html=True)
q_item = st.text_input("Schluter Item #", placeholder="Example: J125MBW/300")
q_desc = st.text_input("Description keywords", placeholder="Example: jolly matte white 1/2")

c1, c2 = st.columns([1, 1])
with c1:
    max_results = st.selectbox("Max results", [10, 25, 50, 100, 200], index=2)
with c2:
    show_table = st.selectbox("View", ["Cards (best on phone)", "Table"], index=0)

search = st.button("Search")
st.markdown("</div>", unsafe_allow_html=True)

# Auto-search when user types (no need to press Search), but keep button for "native" feel
qi = norm(q_item)
qd = norm(q_desc)

should_search = search or qi or qd

if not should_search:
    st.info("Type an Item # or some description keywords.")
    st.stop()

# ----------------------------
# Filter
# ----------------------------
filtered = df
if qi:
    filtered = filtered[filtered["_item_norm"].str.contains(re.escape(qi), na=False)]
if qd:
    tokens = [t for t in qd.split(" ") if t]
    for t in tokens:
        filtered = filtered[filtered["_desc_norm"].str.contains(re.escape(t), na=False)]
        if len(filtered) == 0:
            break

st.write(f"**Matches:** {len(filtered):,}")

# ----------------------------
# Results display
# ----------------------------
display_cols = [c for c in [col_item, col_desc, col_stock, col_spo] if c and c in filtered.columns]
results = filtered[display_cols].head(int(max_results)).copy()

if show_table == "Table":
    st.dataframe(results, use_container_width=True, height=560)
else:
    # Card view
    for _, r in results.iterrows():
        item = r.get(col_item, "") if col_item else ""
        desc = r.get(col_desc, "") if col_desc else ""
        stock = r.get(col_stock, "") if col_stock else ""
        spo = r.get(col_spo, "") if col_spo else ""

        # Use code blocks for easy copy (Streamlit shows a copy button)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(f"<h4>{item}</h4>", unsafe_allow_html=True)
        if desc:
            st.markdown(f"<div class='meta'>{desc}</div>", unsafe_allow_html=True)

        st.markdown("<div class='skus'>", unsafe_allow_html=True)
        if stock:
            st.markdown(f"<div class='pill'><b>Stock</b>: {stock}</div>", unsafe_allow_html=True)
        if spo:
            st.markdown(f"<div class='pill'><b>SPO</b>: {spo}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # Copy-friendly blocks (users can tap copy)
        copy_cols = st.columns(2)
        with copy_cols[0]:
            if stock:
                st.code(stock, language=None)
        with copy_cols[1]:
            if spo:
                st.code(spo, language=None)

        st.markdown("</div>", unsafe_allow_html=True)

# Quick footer tip
st.caption("Tip: tap the copy icon on the SKU blocks to copy into email/POs.")
