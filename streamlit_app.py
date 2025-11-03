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

# ---------------- palette.csv 持久化（工作目录内） ----------------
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
def make_palette(k=6, mode="pastel", base_h=0.60, csv_override=None):
    """csv_override: 若传入 DataFrame/列表，则优先使用该配色"""
    if csv_override is not None:
        if isinstance(csv_override, pd.DataFrame):
            return [(float(r.r), float(r.g), float(r.b)) for r in csv_override.itertuples()]
        else:
            return list(csv_override)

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

# ---------------- 调色板可视化 ----------------
def palette_to_figure(colors, height=1.0):
    """将颜色列表绘制成一条水平色带"""
    if not colors:
        colors = [(0.8, 0.8, 0.8)]
    w = max(4, len(colors) * 0.6)
    fig, ax = plt.subplots(figsize=(w, height))
    ax.axis("off")
    for i, c in enumerate(colors):
        ax.fill_between([i, i + 1], 0, 1, color=c)
        ax.text(i + 0.5, -0.1, str(i + 1), ha="center", va="top", fontsize=9)
    ax.set_xlim(0, len(colors))
    ax.set_ylim(-0.2, 1)
    fig.tight_layout(pad=0.2)
    return fig

# ---------------- 绘图 ----------------
def draw_poster(n_layers=8, wobble=0.15, palette_mode="pastel", seed=0, bg=(0.97, 0.97, 0.97), csv_override=None, base_h=0.60):
    random.seed(int(seed))
    np.random.seed(int(seed))

    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    ax.axis("off")
    ax.set_facecolor(bg)

    palette = make_palette(6, mode=palette_mode, base_h=base_h, csv_override=csv_override)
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

# ---------------- UI：生成参数 ----------------
st.title("🖌️ Interactive Poster (CSV Palette) — with Upload & Preview")

with st.sidebar:
    st.header("Generate")
    seed = st.number_input("Seed", min_value=0, max_value=999999, value=0, step=1)
    n_layers = st.slider("Layers", 3, 20, 8)
    wobble = st.slider("Wobble", 0.01, 0.9, 0.15, 0.01)
    mode = st.selectbox("Palette Mode", ["pastel", "vivid", "mono", "random", "csv"])
    base_h = st.slider("Mono Base Hue (0~1)", 0.0, 1.0, 0.60, 0.01)
    bg_hex = st.color_picker("Background", value="#F7F7F7")

def hex_to_rgb01(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16)/255.0, int(h[2:4], 16)/255.0, int(h[4:6], 16)/255.0)

# ---------------- UI：上传 palette.csv + 预览 + 使用/保存 ----------------
st.subheader("🎨 Palette (CSV-backed)")
st.caption("选择 `csv` 模式时，海报颜色来自 palette.csv。你可以上传一个新 CSV 预览、临时使用，或覆盖保存到当前工作目录。")

uploaded = st.file_uploader("Upload a palette.csv (columns: name,r,g,b in 0~1)", type=["csv"])
csv_override_df = None

def validate_palette_df(df: pd.DataFrame):
    need = {"name", "r", "g", "b"}
    if not need.issubset(set(df.columns)):
        return False, "CSV 必须包含列：name,r,g,b"
    # 数值范围检验
    try:
        for col in ["r", "g", "b"]:
            if df[col].astype(float).lt(0).any() or df[col].astype(float).gt(1).any():
                return False, f"列 {col} 的值必须在 [0,1] 范围内"
    except Exception:
        return False, "r/g/b 列需为数值"
    return True, ""

# 当前磁盘上的 palette.csv
palette_df = read_palette_df()
st.markdown("**Current palette.csv (on disk):**")
st.dataframe(palette_df, use_container_width=True)

# 可视化当前 palette.csv
current_palette_colors = [(float(r.r), float(r.g), float(r.b)) for r in palette_df.itertuples()]
st.pyplot(palette_to_figure(current_palette_colors), clear_figure=True)

if uploaded is not None:
    try:
        df_up = pd.read_csv(uploaded)
        ok, msg = validate_palette_df(df_up)
        if not ok:
            st.error(msg)
        else:
            st.success("上传 CSV 校验通过。下面是预览：")
            st.dataframe(df_up, use_container_width=True)
            st.pyplot(palette_to_figure([(float(r.r), float(r.g), float(r.b)) for r in df_up.itertuples()]), clear_figure=True)
            c1, c2 = st.columns(2)
            if c1.button("仅本次使用（不写入磁盘）"):
                csv_override_df = df_up.copy()
                st.info("已启用上传的配色用于本次预览与生成（不会覆盖 palette.csv）。")
            if c2.button("覆盖保存到 palette.csv"):
                write_palette_df(df_up.copy())
                st.success("已覆盖保存到工作目录 palette.csv。")
                st.experimental_rerun()
    except Exception as e:
        st.error(f"读取上传文件失败：{e}")

# 导出当前 palette.csv
csv_bytes = palette_df.to_csv(index=False).encode("utf-8")
st.download_button("Download current palette.csv", data=csv_bytes, file_name="palette.csv", mime="text/csv")

# ---------------- 生成 + 预览 + 下载 ----------------
fig = draw_poster(
    n_layers=n_layers,
    wobble=wobble,
    palette_mode=("mono" if mode == "mono" else mode),
    seed=seed,
    bg=hex_to_rgb01(bg_hex),
    csv_override=csv_override_df,
    base_h=base_h,
)
st.pyplot(fig)

buf = io.BytesIO()
fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0)
st.download_button(
    "Download PNG",
    data=buf.getvalue(),
    file_name=f"poster_seed{int(seed)}_{mode}.png",
    mime="image/png",
)
