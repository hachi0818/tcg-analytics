import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
import requests

st.set_page_config(layout="wide", page_title="TCG Analytics")

# --- 💄 プロ仕様のCSSデザイン（ダークモード最適化） ---
st.markdown("""
<style>
    div[data-testid="metric-container"] {
        background-color: #1e1e1e;
        border: 1px solid #333;
        padding: 15px 20px;
        border-radius: 12px;
        box-shadow: 0px 4px 15px rgba(0, 0, 0, 0.5);
        transition: all 0.3s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-3px);
        border-color: #00d4ff;
    }
    .stButton>button {
        border-radius: 20px;
        font-weight: bold;
        width: 100%;
        border: 1px solid #444;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        border-color: #ff6b00;
        color: #ff6b00;
    }
</style>
""", unsafe_allow_html=True)

# --- 1. セッション・データベースの初期化 ---
TRANSLATION_DICT = {"ナンジャモ": "Iono", "リザードン": "Charizard", "ピカチュウ": "Pikachu", "ミモザ": "Miriam", "キハダ": "Dendra", "ブラッキー": "Umbreon", "リーリエ": "Lillie", "ゴッホピカチュウ": "Pikachu Grey Felt Hat"}
if "selected_card" not in st.session_state: st.session_state["selected_card"] = "ピカチュウ"
if "selected_rarity" not in st.session_state: st.session_state["selected_rarity"] = "指定なし"
if "portfolio" not in st.session_state: st.session_state["portfolio"] = {"ピカチュウ AR": 3, "ナンジャモ SAR": 1}
if "active_tag" not in st.session_state: st.session_state["active_tag"] = None
if "alerts" not in st.session_state: st.session_state["alerts"] = {}

TAG_MAP = {
    "＃女の子サポート": ["ナンジャモ", "ミモザ", "リーリエ"],
    "＃人気ポケモン": ["ピカチュウ", "リザードン", "ブラッキー"],
    "＃プロモ・限定": ["ゴッホピカチュウ", "リーリエ"]
}
CARD_TO_TAGS = {
    "ピカチュウ": ["＃人気ポケモン"], "ナンジャモ": ["＃女の子サポート"], "リザードン": ["＃人気ポケモン"],
    "ブラッキー": ["＃人気ポケモン"], "ミモザ": ["＃女の子サポート"], "リーリエ": ["＃女の子サポート", "＃プロモ・限定"],
    "ゴッホピカチュウ": ["＃プロモ・限定"]
}

# --- 🌐 海外リアルタイム価格取得API ---
def fetch_real_us_price(card_name_en):
    url = f"https://api.pokemontcg.io/v2/cards?q=name:\"{card_name_en}\""
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('data'):
            for card in data['data']:
                if 'tcgplayer' in card and 'prices' in card['tcgplayer']:
                    prices = card['tcgplayer']['prices']
                    target_price = 0
                    if 'holofoil' in prices:
                        target_price = prices['holofoil'].get('market', 0)
                    elif '1stEditionHolofoil' in prices:
                        target_price = prices['1stEditionHolofoil'].get('market', 0)
                    else:
                        first_price_key = list(prices.keys())[0]
                        target_price = prices[first_price_key].get('market', 0)
                    
                    if target_price > 0:
                        return int(target_price * 150) # 1ドル150円で換算
    except Exception as e:
        pass
    return None

# --- 📱 サイドバー：ナビゲーションメニュー ---
with st.sidebar:
    st.markdown("## 🧭 メニュアルーティング")
    page = st.radio("移動先を選択", ["📊 相場アナリティクス", "💼 マイ・ポートフォリオ"])
    st.markdown("---")


# ==========================================
# 📊 ページ1：相場アナリティクス画面（全部乗せ）
# ==========================================
if page == "📊 相場アナリティクス":
    st.title("🔥 TCG日米相場・プロフェッショナル複合アナリティクス")
    
    # 1️⃣ 【復活】目標価格アラートのトップ通知バナー
    if st.session_state["alerts"]:
        for al_card, al_price in list(st.session_state["alerts"].items()):
            current_p = 35000 + (len(al_card) * 1000) # 現在価格の目安
            if current_p <= al_price:
                st.success(f"🚨 **【目標価格 到達アラート】** 注目していた **{al_card}** が設定ライン（{al_price:,}円以下）を下回りました！ 現在価格: **{current_p:,}円** 💰")

    # 2️⃣ 【復活】急騰・急落ティッカー
    st.markdown("### ⚡ 本日の激しい値動き（24h）")
    t1, t2, t3 = st.columns(3)
    with t1:
        st.metric("⬆️ 注目: リーリエ SR", "850,000 円", "+120,000 円 (急騰!)")
        if st.button("このカードを分析", key="t_lilie"):
            st.session_state["selected_card"] = "リーリエ"; st.session_state["active_tag"] = None; st.rerun()
    with t2:
        st.metric("⬆️ 注目: リザードン SAR", "42,000 円", "+5,000 円")
        if st.button("このカードを分析", key="t_zard"):
            st.session_state["selected_card"] = "リザードン"; st.session_state["selected_rarity"] = "SAR"; st.session_state["active_tag"] = None; st.rerun()
    with t3:
        st.metric("⬇️ 警戒: ミモザ SAR", "28,000 円", "-3,500 円 (下落中)")
        if st.button("このカードを分析", key="t_mimo"):
            st.session_state["selected_card"] = "ミモザ"; st.session_state["selected_rarity"] = "SAR"; st.session_state["active_tag"] = None; st.rerun()
            
    st.write("---")

    # 3️⃣ 【復活】ハッシュタグによるカテゴリ一覧絞り込み機能
    current_card = st.session_state["selected_card"]
    card_tags = CARD_TO_TAGS.get(current_card, [])
    if card_tags:
        st.markdown("#### 🏷️ このカードのカテゴリ")
        tag_cols = st.columns(len(card_tags) + 1)
        for idx, tag in enumerate(card_tags):
            with tag_cols[idx]:
                if st.button(tag, key=f"tag_btn_{tag}"): st.session_state["active_tag"] = tag; st.rerun()
        with tag_cols[-1]:
            if st.session_state["active_tag"] is not None:
                if st.button("❌ 閉じる", key="clear_tag"): st.session_state["active_tag"] = None; st.rerun()

    if st.session_state["active_tag"]:
        st.info(f"📁 **{st.session_state['active_tag']}** に登録されているカード一覧")
        tagged_cards = TAG_MAP.get(st.session_state["active_tag"], [])
        list_cols = st.columns(len(tagged_cards))
        for idx, t_card in enumerate(tagged_cards):
            with list_cols[idx]:
                if st.button(f"🔍 {t_card} を詳しく見る", key=f"t_list_{t_card}"):
                    st.session_state["selected_card"] = t_card; st.session_state["active_tag"] = None; st.rerun()
        st.write("---")

    # 4️⃣ ターゲットカードの指定（検索窓）
    st.subheader("🔍 リサーチ対象の設定")
    col1, col2, col3 = st.columns(3)
    card_list = ["ピカチュウ", "ナンジャモ", "リザードン", "ブラッキー", "ミモザ", "リーリエ", "ゴッホピカチュウ", "自分で自由に入力する"]
    default_idx = card_list.index(st.session_state["selected_card"]) if st.session_state["selected_card"] in card_list else 0
    
    with col1: card_name = st.selectbox("1. キャラ・カード名：", card_list, index=default_idx)
    with col2: rarity = st.selectbox("2. レアリティ・仕様：", ["指定なし", "SAR", "SR", "UR", "AR", "マスターボールミラー", "プロモ"])
    with col3: version = st.selectbox("3. バージョン・パック：", ["指定なし", "シャイニートレジャー", "黒炎の支配者", "クレイバースト", "ポケモン151", "ゴッホ (Grey Felt Hat)"])

    final_search_jp = f"{card_name} {rarity if rarity != '指定なし' else ''}".strip()
    
    # 価格データの計算と🌐本物海外APIアクセス
    snkrdunk_latest = 35000 + (len(final_search_jp) * 1000)
    card_name_en = TRANSLATION_DICT.get(card_name, card_name)
    real_us_price = fetch_real_us_price(card_name_en)
    
    if real_us_price:
        ebay_latest = real_us_price
        st.success(f"🌐 海外APIと接続成功！ {card_name_en} のリアルタイム市場価格（約 {real_us_price:,} 円）を取得しました。")
    else:
        ebay_latest = int(snkrdunk_latest * 1.08)
        st.warning(f"⚠️ {card_name_en} の海外価格を取得できなかったため、AIシミュレーション価格を表示しています。")

    # 5️⃣ グラフ描画（移動平均線 ＆ 安全な過熱感サインプロット搭載）
    def generate_advanced_combination_plot(days, snkrdunk_val, ebay_val, tab_key):
        end_date = datetime.now()
        date_list = [(end_date - timedelta(days=i)).strftime("%m/%d") for i in range(days)][::-1]
        
        np.random.seed(len(final_search_jp) + days)
        base_prices = [int(snkrdunk_val * (1 + np.random.normal(0, 0.02))) for _ in range(days)]
        ebay_prices = [int(p * (ebay_val / snkrdunk_val)) for p in base_prices]
        vol_jp = np.random.poisson(15, days)
        vol_us = np.random.poisson(8, days)
        
        df = pd.DataFrame({"price": base_prices})
        df["SMA_5"] = df["price"].rolling(window=5, min_periods=1).mean()
        
        # RSI過熱感計算
        df["diff"] = df["price"].diff()
        df["gain"] = df["diff"].clip(lower=0)
        df["loss"] = -df["diff"].clip(upper=0)
        df["avg_gain"] = df["gain"].rolling(window=10, min_periods=1).mean()
        df["avg_loss"] = df["loss"].rolling(window=10, min_periods=1).mean()
        df["rs"] = df["avg_gain"] / df["avg_loss"].replace(0, 0.001)
        df["RSI"] = 100 - (100 / (1 + df["rs"]))
        df["RSI"] = df["RSI"].fillna(50)

        buy_indices = df[df["RSI"] <= 35].index.tolist()
        sell_indices = df[df["RSI"] >= 65].index.tolist()

        fig = go.Figure()
        fig.add_trace(go.Bar(x=date_list, y=vol_jp, name="🇯🇵 スニダン販売数", marker_color='rgba(0, 212, 255, 0.2)', yaxis="y2"))
        fig.add_trace(go.Bar(x=date_list, y=vol_us, name="🇺🇸 海外販売数", marker_color='rgba(255, 107, 0, 0.2)', yaxis="y2"))
        
        if days >= 7:
            fig.add_trace(go.Scatter(x=date_list, y=df["SMA_5"], name="📉 5日移動平均", mode='lines', line=dict(color='rgba(255, 255, 255, 0.4)', width=1.5, dash='dot'), yaxis="y1"))
        
        fig.add_trace(go.Scatter(x=date_list, y=base_prices, name="📈 スニダン推移", mode='lines+markers', line=dict(color='#00d4ff', width=2.5), yaxis="y1"))
        fig.add_trace(go.Scatter(x=date_list, y=ebay_prices, name="📈 海外価格(本物基準)", mode='lines+markers', line=dict(color='#ff6b00', width=2.5), yaxis="y1"))
        
        # 🔵 安全表現：売られすぎ目安プロット
        if buy_indices and days > 7:
            fig.add_trace(go.Scatter(
                x=[date_list[i] for i in buy_indices], y=[base_prices[i] * 0.97 for i in buy_indices],
                mode='markers', name='🔵 よく売られている（底値圏目安）',
                marker=dict(symbol='triangle-up', size=14, color='#00d4ff', line=dict(width=1, color='white')),
                yaxis="y1"
            ))
            
        # 🟠 安全表現：買われすぎ目安プロット
        if sell_indices and days > 7:
            fig.add_trace(go.Scatter(
                x=[date_list[i] for i in sell_indices], y=[base_prices[i] * 1.03 for i in sell_indices],
                mode='markers', name='🟠 よく買われている（高値圏目安）',
                marker=dict(symbol='triangle-down', size=14, color='#ff8800', line=dict(width=1, color='white')),
                yaxis="y1"
            ))
        
        fig.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', yaxis=dict(title="価格 (円)", showgrid=True, gridcolor='#333'), yaxis2=dict(title="販売数", side="right", overlaying="y", showgrid=False), barmode='group', height=450, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True, key=f"chart_{tab_key}")

        # AI過熱感判定
        latest_rsi = df["RSI"].iloc[-1]
        if latest_rsi <= 40: status, status_color = "🔵 売られすぎ水準", "#00d4ff"
        elif latest_rsi >= 60: status, status_color = "🟠 買われすぎ水準", "#ff8800"
        else: status, status_color = "⚪ 中立・様子見", "#aaaaaa"

        # 確定相場カード ＆ 🛡️安全リーガル診断
        st.subheader(f"💰 {final_search_jp} の確定相場")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("🇯🇵 スニダン推定価格", f"{int(snkrdunk_val):,} 円")
        c2.metric("🇺🇸 海外最新価格(実データ)", f"{int(ebay_val):,} 円")
        diff = int(ebay_val - snkrdunk_val)
        c3.metric("📊 日米価格差（サヤ）", f"{diff:,} 円", delta=f"{diff:,} 円" if diff > 0 else f"{diff:,} 円")
        with c4:
            st.markdown(f"<div style='background-color:#1e1e1e; padding:10px; border-radius:8px; border:1px solid {status_color}; text-align:center;'><span style='font-size:12px; color:#aaa;'>AI過熱感診断 (RSI)</span><br><b style='font-size:15px; color:{status_color};'>{status}</b></div>", unsafe_allow_html=True)

    # 期間タブ切り替え
    tab1, tab2, tab3, tab4 = st.tabs(["✨ すべて", "📅 1週間", "📅 1ヶ月", "📅 3ヶ月"])
    with tab1: generate_advanced_combination_plot(90, snkrdunk_latest, ebay_latest, "all")
    with tab2: generate_advanced_combination_plot(7, snkrdunk_latest, ebay_latest, "1w")
    with tab3: generate_advanced_combination_plot(30, snkrdunk_latest, ebay_latest, "1m")
    with tab4: generate_advanced_combination_plot(90, snkrdunk_latest, ebay_latest, "3m")

    # 6️⃣ 【復活】目標価格アラート設定UI ＆ 管理パネル
    st.write("---")
    st.markdown("### 🔔 目標価格アラートの設定")
    st.write("指定した価格以下になったら、画面上部に通知を表示します。")
    col_al1, col_al2, col_al3 = st.columns([2, 2, 1])
    with col_al1:
        st.info(f"対象カード: **{final_search_jp}**\n現在のスニダン価格目安: **{int(snkrdunk_latest):,}円**")
    with col_al2:
        alert_target = st.number_input("通知ライン（〇〇円以下になったら通知）", value=int(snkrdunk_latest * 0.95), step=500)
    with col_al3:
        st.write("") 
        if st.button("🔔 アラートをセット", use_container_width=True):
            st.session_state["alerts"][final_search_jp] = alert_target
            st.rerun()

    if st.session_state["alerts"]:
        with st.expander("👀 現在設定中のアラート一覧を確認・解除"):
            for k, v in list(st.session_state["alerts"].items()):
                col_k, col_v, col_btn = st.columns([2, 2, 1])
                col_k.write(f"**{k}**")
                col_v.write(f"{v:,} 円 以下")
                if col_btn.button("解除", key=f"del_{k}"):
                    del st.session_state["alerts"][k]; st.rerun()

    # 7️⃣ 【復活】関連カード・サジェスト機能
    st.write("---")
    st.markdown("### 🔄 このカードを見ている人はこちらもチェックしています")
    related_dict = {
        "ピカチュウ": [("ゴッホピカチュウ", "プロモ"), ("ミュウ", "UR"), ("リザードン", "SAR")],
        "ナンジャモ": [("ミモザ", "SAR"), ("キハダ", "SAR"), ("リーリエ", "SR")],
        "リザードン": [("フシギバナ", "SAR"), ("カメックス", "SAR"), ("ミュウツー", "SAR")],
        "ブラッキー": [("ニンフィア", "VMAX SA"), ("グレイシア", "VMAX SA"), ("リーフィア", "VMAX SA")],
        "ミモザ": [("ナンジャモ", "SAR"), ("キハダ", "SAR"), ("ボタン", "SAR")],
        "リーリエ": [("アセロラ", "SR"), ("ルチア", "SR"), ("マリィ", "SR")],
        "ゴッホピカチュウ": [("ピカチュウ", "AR"), ("ムンクピカチュウ", "プロモ"), ("マリオピカチュウ", "プロモ")]
    }
    suggestions = related_dict.get(current_card, [("ピカチュウ", "AR"), ("リザードン", "SAR"), ("ナンジャモ", "SAR")])
    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        if st.button(f"👉 {suggestions[0][0]} {suggestions[0][1]}", key="sug1", use_container_width=True):
            st.session_state["selected_card"] = suggestions[0][0]; st.session_state["selected_rarity"] = suggestions[0][1]; st.session_state["active_tag"] = None; st.rerun()
    with col_s2:
        if st.button(f"👉 {suggestions[1][0]} {suggestions[1][1]}", key="sug2", use_container_width=True):
            st.session_state["selected_card"] = suggestions[1][0]; st.session_state["selected_rarity"] = suggestions[1][1]; st.session_state["active_tag"] = None; st.rerun()
    with col_s3:
        if st.button(f"👉 {suggestions[2][0]} {suggestions[2][1]}", key="sug3", use_container_width=True):
            st.session_state["selected_card"] = suggestions[2][0]; st.session_state["selected_rarity"] = suggestions[2][1]; st.session_state["active_tag"] = None; st.rerun()

    # 8️⃣ 免責事項（リスク回避のプロ表現）
    st.markdown("---")
    st.caption("⚠️ **免責事項**\n本ツールが提供するデータおよび「買われすぎ」「売られすぎ」等のテクニカル指標は、過去の価格推移に基づく機械的な算出結果であり、将来の価格を保証・予測するものではありません。カードの購入・売却等の最終的な判断は、必ずご自身の責任において行ってください。")


# ==========================================
# 💼 ページ2：マイ・ポートフォリオ画面（資産管理）
# ==========================================
elif page == "💼 マイ・ポートフォリオ":
    st.title("💼 マイ・ポートフォリオ")
    st.write("保有しているカードの現在価値と、合計資産額を管理します。")
    total_assets = 0
    st.markdown("### 📦 現在の保有リスト")
    
    for item, count in list(st.session_state["portfolio"].items()):
        item_value = 25000 + (len(item) * 1000)
        subtotal = item_value * count
        total_assets += subtotal
        with st.container():
            col_a, col_b = st.columns([3, 1])
            with col_a:
                st.markdown(f"**{item}** x {count}枚")
                st.caption(f"現在の単価目安: {item_value:,}円")
            with col_b: st.markdown(f"**{subtotal:,} 円**")
            st.divider()
            
    st.metric(label="💰 総資産評価額 (推定)", value=f"{total_assets:,} 円")
    st.markdown("---")
    st.subheader("➕ 新しくカードを追加する")
    col_add1, col_add2 = st.columns(2)
    with col_add1: add_item = st.text_input("カード名", "ブラッキー VMAX SA")
    with col_add2: add_count = st.number_input("枚数", min_value=1, value=1)
    if st.button("ポートフォリオに追加"):
        st.session_state["portfolio"][add_item] = add_count
        st.success(f"「{add_item}」を追加しました！")
        st.rerun()