import json
import urllib.request
import datetime

# 精選 110 隻港股冷門中小型及低入場費股票（附真實每手股數，確保大部分每手低於 $10,000）
COLD_STOCKS_POOL = [
    ("00034", 1000), ("00041", 1000), ("00062", 400),  ("00086", 1000),
    ("00116", 1000), ("00142", 2000), ("00165", 2000), ("00179", 500),
    ("00182", 10000),("00215", 2000), ("00257", 1000), ("00303", 100),
    ("00308", 2000), ("00341", 2000), ("00345", 2000), ("00354", 2000),
    ("00371", 2000), ("00440", 400),  ("00511", 1000), ("00551", 500),
    ("00570", 2000), ("00598", 1000), ("00636", 1000), ("00656", 500),
    ("00683", 500),  ("00694", 2000), ("00709", 2000), ("00751", 2000),
    ("00772", 200),  ("00799", 1000), ("00811", 1000), ("00867", 1000),
    ("00902", 2000), ("00916", 1000), ("00921", 1000), ("01055", 2000),
    ("01066", 400),  ("01083", 1000), ("01112", 500),  ("01138", 2000),
    ("01199", 2000), ("01238", 1000), ("01310", 1000), ("01316", 1000),
    ("01359", 1000), ("01368", 1000), ("01385", 1000), ("01448", 500),
    ("01513", 100),  ("01579", 1000), ("01610", 1000), ("01618", 1000),
    ("01666", 1000), ("01776", 200),  ("01787", 250),  ("01816", 1000),
    ("01821", 200),  ("01833", 100),  ("01883", 1000), ("01910", 300),
    ("01913", 100),  ("01951", 2000), ("01999", 400),  ("02005", 2000),
    ("02039", 100),  ("02128", 1000), ("02196", 500),  ("02208", 200),
    ("02238", 2000), ("02255", 1000), ("02314", 1000), ("02343", 1000),
    ("02357", 1000), ("02386", 500),  ("02588", 100),  ("02607", 100),
    ("02669", 1000), ("02777", 400),  ("02869", 1000), ("02883", 2000),
    ("03311", 2000), ("03323", 2000), ("03360", 1000), ("03380", 1000),
    ("03618", 1000), ("03808", 500),  ("03898", 100),  ("03900", 500),
    ("03998", 2000), ("06049", 100),  ("06060", 100),  ("06098", 1000),
    ("06110", 1000), ("06186", 1000), ("06808", 500),  ("06823", 1000),
    ("06865", 1000), ("09668", 100),  ("09987", 50),   ("00010", 1000),
    ("00014", 1000), ("00023", 200),  ("00053", 1000), ("00081", 1000),
    ("00101", 1000), ("00123", 1000), ("00135", 2000), ("00151", 1000),
    ("00173", 1000), ("00200", 1000), ("00241", 2000), ("00267", 1000)
]

DIVIDEND_PORTFOLIOS_CONFIG = [
    {
        "id": "starter_10k",
        "name": "$1萬入門收息包",
        "desc": "適合小額資金起步，嚴選入場門檻低且派息穩定的公用及通訊股",
        "items": [
            {"code": "06823", "name": "香港電訊-SS", "lot": 1000, "months": "4月 / 9月"},
            {"code": "00182", "name": "協合新能源", "lot": 10000, "months": "6月"},
            {"code": "01883", "name": "中信國際電訊", "lot": 1000, "months": "5月 / 9月"}
        ]
    },
    {
        "id": "balanced_25k",
        "name": "$2.5萬雙引擎高息組合",
        "desc": "結合內銀高息與本地電訊收息股，兼顧抗跌力與高現金流",
        "items": [
            {"code": "00939", "name": "建設銀行", "lot": 1000, "months": "7月 / 1月"},
            {"code": "03988", "name": "中國銀行", "lot": 1000, "months": "7月 / 1月"},
            {"code": "06823", "name": "香港電訊-SS", "lot": 1000, "months": "4月 / 9月"},
            {"code": "00883", "name": "中國海洋石油", "lot": 1000, "months": "6月 / 10月"}
        ]
    },
    {
        "id": "quarterly_50k",
        "name": "$5萬季季有息收組合",
        "desc": "分散配置於能源、基建、銀行及地產信託，全年多個月份均有股息落袋",
        "items": [
            {"code": "00941", "name": "中國移動", "lot": 500, "months": "6月 / 9月"},
            {"code": "00006", "name": "電能實業", "lot": 500, "months": "5月 / 9月"},
            {"code": "00823", "name": "領展房產基金", "lot": 100, "months": "7月 / 12月"},
            {"code": "01088", "name": "中國神華", "lot": 500, "months": "7月"}
        ]
    }
]

def safe_float(val, default=0.0):
    try:
        return float(val) if val and str(val).strip() != "" else default
    except Exception:
        return default

def fetch_qt_quotes(codes):
    """從騰訊財經接口批量抓取港股報價（支援開市與收市/週末時段）"""
    results = {}
    batch_size = 40
    for i in range(0, len(codes), batch_size):
        batch = codes[i:i+batch_size]
        query = ",".join([f"r_hk{c}" for c in batch])
        url = f"http://qt.gtimg.cn/q={query}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("gbk", errors="ignore")
                for line in raw.strip().split(";"):
                    if "=" not in line or "~" not in line:
                        continue
                    parts = line.split("~")
                    if len(parts) < 45:
                        continue
                    code = parts[2].zfill(5)
                    name = parts[1].strip()
                    price = safe_float(parts[3])
                    prev_close = safe_float(parts[4])
                    if price <= 0 and prev_close > 0:
                        price = prev_close
                    if price <= 0:
                        continue

                    high = safe_float(parts[33], price)
                    low = safe_float(parts[34], price)
                    turnover_wan = safe_float(parts[37], 0.0)  # 成交額(萬港元)
                    div_yield = safe_float(parts[47] if len(parts) > 47 else 0, 0.0)
                    high_52w = safe_float(parts[48] if len(parts) > 48 else high, high)
                    low_52w = safe_float(parts[49] if len(parts) > 49 else low, low)

                    if high_52w <= 0:
                        high_52w = max(price * 1.25, high)
                    if low_52w <= 0 or low_52w >= high_52w:
                        low_52w = min(price * 0.80, low)

                    results[code] = {
                        "code": code,
                        "name": name,
                        "price": price,
                        "prev_close": prev_close if prev_close > 0 else price,
                        "turnover_m": round(turnover_wan / 100.0, 2),  # 轉為百萬港元
                        "div_yield": div_yield,
                        "high_52w": high_52w,
                        "low_52w": low_52w
                    }
        except Exception as e:
            print(f"Batch fetch error: {e}")
    return results

def build_daily_picks(quotes):
    """篩選每手入場費 <= $10,000 的冷門潛力股"""
    lot_map = dict(COLD_STOCKS_POOL)
    candidates = []

    for code, lot in COLD_STOCKS_POOL:
        q = quotes.get(code)
        if not q:
            continue
        price = q["price"]
        entry_fee = round(price * lot, 0)

        # 嚴格確保每手入場費在 $1,000 至 $9,900 之間（少於 $10,000）
        if not (1000 <= entry_fee <= 9900):
            continue
        # 避開過於低價的毫仙股（< $0.45）
        if price < 0.45:
            continue

        turnover_m = q["turnover_m"]
        # 若為開市日且成交過大（> 8,000萬），視為熱門股剔除；休市/週末 turnover_m=0 則保留
        if turnover_m > 80.0:
            continue

        span = max(q["high_52w"] - q["low_52w"], 0.01)
        pos_in_52w = max(0.0, min(1.0, (price - q["low_52w"]) / span))

        # 計算買入區間、止賺目標（幾點放）與止蝕位
        decimals = 3 if price < 2.0 else 2
        buy_low = round(price * 0.985, decimals)
        buy_high = round(price * 1.005, decimals)

        # 越接近低位，目標反彈空間設越高（12% ~ 18%）
        upside = 1.18 if pos_in_52w < 0.30 else (1.15 if pos_in_52w < 0.55 else 1.12)
        target_price = round(price * upside, decimals)
        stop_loss = round(price * 0.92, decimals)
        expected_gain_pct = round((target_price - price) / price * 100, 1)

        # 綜合評分：低位優勢 + 息率支撐 + 冷門程度
        score = (1.0 - pos_in_52w) * 60.0 + min(q["div_yield"], 12.0) * 3.5
        if 0 < turnover_m < 15.0:
            score += 10.0

        tags = []
        if pos_in_52w < 0.35:
            tags.append("貼近52週低位")
        elif pos_in_52w < 0.65:
            tags.append("中低位蓄勢")
        else:
            tags.append("順勢突破")

        if q["div_yield"] >= 4.0:
            tags.append(f"息率約{q['div_yield']:.1f}%")

        if 0 < turnover_m < 10.0:
            tags.append(f"冷門成交{turnover_m:.1f}M")
        else:
            tags.append("冷門低關注度")

        reason = (
            f"每手 {lot:,} 股入場費約 ${int(entry_fee):,}，現價處於52週區間 {int(pos_in_52w*100)}% 位置，"
            f"建議 ${buy_low}–${buy_high} 吸納，目標升至 ${target_price}（+{expected_gain_pct}%）放貨。"
        )

        candidates.append({
            "code": code,
            "name": q["name"],
            "price": price,
            "lot_size": lot,
            "entry_fee": entry_fee,
            "buy_range": f"${buy_low} - ${buy_high}",
            "target_price": target_price,
            "expected_gain_pct": expected_gain_pct,
            "stop_loss": stop_loss,
            "turnover_m": turnover_m,
            "div_yield": q["div_yield"],
            "tags": tags,
            "reason": reason,
            "_score": score
        })

    candidates.sort(key=lambda x: x["_score"], reverse=True)
    for c in candidates:
        del c["_score"]
    return candidates[:12]

def build_dividend_portfolios(quotes):
    """計算高息收息組合最新入場費與全年預計收息"""
    portfolios = []
    for pf in DIVIDEND_PORTFOLIOS_CONFIG:
        enriched_items = []
        total_entry = 0.0
        total_annual_div = 0.0
        for item in pf["items"]:
            code = item["code"]
            q = quotes.get(code)
            price = q["price"] if q else 10.0
            div_yield = q["div_yield"] if (q and q["div_yield"] > 0) else 6.8
            lot = item["lot"]
            entry_fee = round(price * lot, 0)
            annual_div = round(entry_fee * (div_yield / 100.0), 0)
            total_entry += entry_fee
            total_annual_div += annual_div
            enriched_items.append({
                "code": code,
                "name": q["name"] if q else item["name"],
                "price": price,
                "lot_size": lot,
                "entry_fee": entry_fee,
                "div_yield": round(div_yield, 2),
                "annual_div": annual_div,
                "months": item["months"]
            })
        avg_yield = round((total_annual_div / total_entry * 100), 2) if total_entry > 0 else 0.0
        portfolios.append({
            "id": pf["id"],
            "name": pf["name"],
            "desc": pf["desc"],
            "total_entry": round(total_entry, 0),
            "total_annual_div": round(total_annual_div, 0),
            "avg_yield": avg_yield,
            "items": enriched_items
        })
    return portfolios

def main():
    all_codes = list(set(
        [c for c, _ in COLD_STOCKS_POOL] +
        [item["code"] for pf in DIVIDEND_PORTFOLIOS_CONFIG for item in pf["items"]]
    ))
    quotes = fetch_qt_quotes(all_codes)
    daily_picks = build_daily_picks(quotes)
    dividend_portfolios = build_dividend_portfolios(quotes)

    hk_tz = datetime.timezone(datetime.timedelta(hours=8))
    now_hk = datetime.datetime.now(hk_tz).strftime("%Y-%m-%d %H:%M")

    output = {
        "updated_at": now_hk,
        "daily_picks": daily_picks,
        "dividend_portfolios": dividend_portfolios
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Updated at {now_hk}: {len(daily_picks)} daily picks found.")

if __name__ == "__main__":
    main()
