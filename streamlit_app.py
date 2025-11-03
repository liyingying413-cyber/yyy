import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import hsv_to_rgb
import random, math, os, io
import pandas as pd

# ---------------- 基本设置 ----------------
st.set_page_config(page_title="Interactive Poster — CSV Palette + Streamlit", layout="centered")
FIGSIZE = (6, 8)
DPI = 100
PALETTE_FILE = "palette.csv"

# ---------------- 形状函数 ----------------
def blob(center=(0.5, 0.5), r=0.3, points=200, wobble=0.15):
    angles = np.linspace(0, 2 * math.pi, points, endpoint=False)
    radii = r * (1 + wobble * (np.random.rand(points) - 0.5))
    x = center[0] + radii * np.cos(angles)
    y = center[1] + radii * np.sin(angles)
    return x, y

# ---------------- palette.csv 初始化 ----------------
def ensure_palette_csv():
    if not os.path.exists(PALETTE_FILE):
        df_init = pd.DataFrame(
            [
                {"name": "sky", "r": 0.4, "g": 0.7, "b": 1.0},
                {"name": "sun", "r": 1.0, "g": 0.8, "b": 0.2},
                {"name": "forest", "r": 0.2, "g": 0.6, "b": 0.3},
            ]
        )
        df_init.to_csv(PALETTE_FILE, index=False)

def read_palette_df():
    ensure_palette_csv()
    return pd.read_csv(PALETTE_FILE)

def write_palette_df(df: pd.DataFrame):
    df.to_csv(PALETTE_FILE, index=False)

def load_csv_palette():
    df = read_palette_df()
    return [(float(row.r), float(row.g), float(row.b)) for row in df.itertuples()]

# ---------------- 颜色生成 ----------------
def make_palette(k=6, mode="pastel", base_h=0.60):
    if mode == "csv":
        return load_csv_palette()

    cols = []
    for _ in range(k):
        if mode == "pastel":
            h = random.random()
            s = random.uniform(0.15, 0.35)
            v = random.uniform(0.9, 1.0)
        elif mode == "vivid":
            h = random.random()
            s = random.uniform(0.8, 1.0)
            v = random.uniform(0.8, 1.0)
        elif mode == "mono":
            h = base_h
            s = random.uniform(0.2, 0.6)
            v = random.uniform(0.5, 1.0)
        else:  # random
            h = random.random()
            s = random.uniform(0.3, 1.0)
            v = random.uniform(0.5, 1.0)
        cols.append(tuple(hsv_to_rgb([h, s, v])))
    return cols

# ---------------- 绘图 ----------------
def draw_poster(n_layers=8, wobble=0.15, palette_mode="pastel", seed=0, bg=(0.97, 0.97, 0.97)):
    random.seed(int(seed))
    np.random.seed(int(seed))

    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    ax.axis("off")
    ax.set_facecolor(bg)

    palette = make_palette(6, mode=palette_mode)
    # 如果 palette.csv 为空，给个兜底色
    if palette_mode == "csv" and len(palette) == 0:
        palette = [(0.8, 0.8, 0.8)]

    for _ in range(int(n_layers)):
        cx, cy = random.random(), random.random()
        rr = random.uniform(0.15, 0.45)
        x, y = blob((cx, cy), r=rr, wobble=float(wobble))
        color = random.choice(palette)
        alpha = random.uniform(0.3, 0.6)
        ax.fill(x, y, color=color, alpha=alpha, edgecolor=(0, 0, 0, 0))

    ax.text(0.05, 0.95, f"Interactive Poster • {palette_mode}",
            transform=ax.transAxes, fontsize=12, weight="bold")

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    fig.tight_layout(pad=0)
    return fig

# ---------------- UI：左侧控制区 ----------------
st.title("🖌️ Interactive Poster (CSV Palette)")

# 生成参数
with st.sidebar:
    st.header("Generate")
    seed = st.number_input("Seed", min_value=0, max_value=999999, value=0, step=1)
    n_layers = st.slider("Layers", 3, 20, 8)
    wobble = st.slider("Wobble", 0.01, 0.9, 0.15, 0.01)
    mode = st.selectbox("Palette Mode", ["pastel", "vivid", "mono", "random", "csv"])
    base_h = st.slider("Mono Base Hue (0~1)", 0.0, 1.0, 0.60, 0.01)
    bg_hex = st.color_picker("Background", value="#F7F7F7")

# 背景 hex -> 0~1 RGB
def hex_to_rgb01(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16)/255.0, int(h[2:4], 16)/255.0, int(h[4:6], 16)/255.0)

# ---------------- UI：调色板编辑（针对 csv 模式） ----------------
st.subheader("🎨 Palette (CSV-backed)")
st.caption("当选择 `csv` 模式时，海报颜色来自仓库中的 palette.csv。你可以在这里增删改。")

palette_df = read_palette_df()
st.dataframe(palette_df, use_container_width=True)

with st.expander("➕ Add a color"):
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1])
    name_new = c1.text_input("Name", value="new_color")
    r_new = c2.number_input("R (0~1)", 0.0, 1.0, 0.5, 0.01)
    g_new = c3.number_input("G (0~1)", 0.0, 1.0, 0.5, 0.01)
    b_new = c4.number_input("B (0~1)", 0.0, 1.0, 0.5, 0.01)
    if st.button("Add"):
        df = read_palette_df()
        df = pd.concat([df, pd.DataFrame([{"name": name_new, "r": r_new, "g": g_new, "b": b_new}])], ignore_index=True)
        write_palette_df(df)
        st.success(f"Added '{name_new}' to palette.csv")
        st.experimental_rerun()

with st.expander("✏️ Update a color"):
    all_names = list(palette_df["name"]) if not palette_df.empty else []
    if all_names:
        to_update = st.selectbox("Select color", all_names)
        c1, c2, c3 = st.columns(3)
        r_u = c1.number_input("New R (0~1)", 0.0, 1.0, float(palette_df.loc[palette_df["name"] == to_update, "r"].values[0]), 0.01)
        g_u = c2.number_input("New G (0~1)", 0.0, 1.0, float(palette_df.loc[palette_df["name"] == to_update, "g"].values[0]), 0.01)
        b_u = c3.number_input("New B (0~1)", 0.0, 1.0, float(palette_df.loc[palette_df["name"] == to_update, "b"].values[0]), 0.01)
        if st.button("Update"):
            df = read_palette_df()
            if to_update in df["name"].values:
                idx = df.index[df["name"] == to_update][0]
                df.at[idx, "r"] = r_u
                df.at[idx, "g"] = g_u
                df.at[idx, "b"] = b_u
                write_palette_df(df)
                st.success(f"Updated '{to_update}'")
                st.experimental_rerun()
    else:
        st.info("palette.csv 为空，先添加一条颜色。")

with st.expander("🗑️ Delete a color"):
    all_names2 = list(palette_df["name"]) if not palette_df.empty else []
    if all_names2:
        to_delete = st.selectbox("Select color to delete", all_names2, key="del")
        if st.button("Delete"):
            df = read_palette_df()
            df = df[df["name"] != to_delete]
            write_palette_df(df)
            st.warning(f"Deleted '{to_delete}'")
            st.experimental_rerun()
    else:
        st.info("palette.csv 为空，无可删除项。")

# ---------------- 生成并展示 ----------------
fig = draw_poster(
    n_layers=n_layers,
    wobble=wobble,
    palette_mode=("mono" if mode == "mono" else mode),
    seed=seed,
    bg=hex_to_rgb01(bg_hex),
)

st.pyplot(fig)

# ---------------- 下载 PNG ----------------
buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0)
st.download_button(
    "Download PNG",
    data=buf.getvalue(),
    file_name=f"poster_seed{int(seed)}_{mode}.png",
    mime="image/png",
)
