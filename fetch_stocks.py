import json
import urllib.request
import datetime
import math

# 港股冷門中小型股觀察池（涵蓋工業、消費、公用、科技、物管、本地股等）
WATCHLIST_CODES = [
    "00034", "00041", "00053", "00062", "00086", "00116", "00142", "00165",
    "00179", "00182", "00215", "00257", "00303", "00308", "00341", "00345",
    "00354", "00371", "00440", "00511", "00522", "00551", "00570", "00598",
    "00636", "00656", "00683", "00694", "00709", "00751", "00772", "00799",
    "00811", "00867", "00881", "00902", "00916", "00921", "00966", "01055",
    "01066", "01083", "01112", "01138", "01199", "01238", "01310", "01316",
    "01336", "01359", "01368", "01385", "01448", "01513", "01548", "01579",
    "01610", "01618", "01666", "01776", "01787", "01816", "01821", "01833",
    "01883", "01910", "01913", "01951", "01972", "01999", "02005", "02039",
    "02128", "02196", "02208", "02238", "02255", "02314", "02343", "02357",
    "02386", "02588", "02607", "02669", "02777", "02869", "02883", "03311",
    "03323", "03360", "03380", "03606", "03618", "03808", "03898", "03900",
    "03998", "06049", "06060", "06098", "06110", "06186", "06808", "06823",
    "06865", "09668", "09926", "09987", "09992"
]

# 高息收息組合固定追蹤池（包含每手股數、派息月份、派息習慣）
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

def fetch_qt_quotes(codes):
    """從騰訊財經接口批量抓取港股即時行情"""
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
                    if len(parts) < 55:
                        continue
                    code = parts[2].zfill(5)
                    name = parts[1].strip()
                    price = float(parts[3]) if parts[3] else 0.0
                    prev_close = float(parts[4]) if parts[4] else 0.0
                    high = float(parts[33]) if parts[33] else price
                    low = float(parts[34]) if parts[34] else price
                    turnover_hkd = float(parts[37]) * 10000 if parts[37] else 0.0  # 成交額(元)
                    pe = float(parts[39]) if parts[39] and parts[39] != "" else 0.0
                    div_yield = float(parts[47]) if parts[47] and parts[47] != "" else 0.0
                    high_52w = float(parts[48]) if parts[48] and parts[48] != "" else high
                    low_52w = float(parts[49]) if parts[49] and parts[49] != "" else low
                    # 騰訊接口中第53或60欄位通常為每手股數，若無法解析則按價格區間推算標準手數
                    lot_size = 0
                    for idx in [53, 60]:
                        if len(parts) > idx and parts[idx].isdigit() and int(parts[idx]) >= 100:
                            lot_size = int(parts[idx])
                            break
                    if lot_size == 0:
                        if price < 1.0:
                            lot_size = 2000
                        elif price < 5.0:
                            lot_size = 1000
                        elif price < 15.0:
                            lot_size = 500
                        else:
                            lot_size = 100

                    if price > 0:
                        results[code] = {
                            "code": code,
                            "name": name,
                            "price": price,
                            "prev_close": prev_close,
                            "change_pct": round((price - prev_close) / prev_close * 100, 2) if prev_close > 0 else 0.0,
                            "high": high,
                            "low": low,
                            "turnover_hkd": turnover_hkd,
                            "pe": pe,
                            "div_yield": div_yield,
                            "high_52w": high_52w,
                            "low_52w": low_52w,
                            "lot_size": lot_size
                        }
        except Exception as e:
            print(f"Batch fetch error: {e}")
    return results

def build_daily_picks(quotes):
    """篩選每手入場費 <= $10,000 且成交偏冷門的潛力股"""
    candidates = []
    for code, q in quotes.items():
        price = q["price"]
        lot = q["lot_size"]
        entry_fee = round(price * lot, 2)
        turnover_m = q["turnover_hkd"] / 1_000_000.0  # 百萬港元

        # 條件1：每手入場費在 $1,200 至 $9,800 之間（確保少於1萬且非仙股陷阱）
        if not (1200 <= entry_fee <= 9800):
            continue
        # 條件2：股價大於 $0.50，避免極端毫仙股
        if price < 0.50:
            continue
        # 條件3：成交額偏冷門（10萬 至 3,500萬港元之間，避開大熱指數股）
        if not (0.1 <= turnover_m <= 35.0):
            continue

        # 計算位置分數：越接近52週低位且有基本面/派息支撐越優先
        span = max(q["high_52w"] - q["low_52w"], 0.01)
        pos_in_52w = (price - q["low_52w"]) / span  # 0代表52週最低，1代表52週最高
        if pos_in_52w > 0.65:
            continue  # 避開已炒高的股票

        # 計算建議買入區間、止賺目標（幾點放）及止蝕位
        buy_low = round(price * 0.985, 3 if price < 2 else 2)
        buy_high = round(price * 1.005, 3 if price < 2 else 2)
        # 目標升幅設定於 12% 至 18% 之間（視乎股價波幅與低位空間）
        upside_ratio = 1.15 if pos_in_52w < 0.35 else 1.12
        target_price = round(price * upside_ratio, 3 if price < 2 else 2)
        stop_loss = round(price * 0.92, 3 if price < 2 else 2)
        expected_gain_pct = round((target_price - price) / price * 100, 1)

        # 評分排序（低位 + 有息率 + 成交適中）
        score = (1 - pos_in_52w) * 50 + min(q["div_yield"], 10) * 3
        reason_tags = []
        if pos_in_52w < 0.30:
            reason_tags.append("貼近52週低位")
        else:
            reason_tags.append("中低位橫行蓄勢")
        if q["div_yield"] >= 4.0:
            reason_tags.append(f"息率約{q['div_yield']:.1f}%")
        if turnover_m < 5.0:
            reason_tags.append("極冷門低成交")
        else:
            reason_tags.append("冷門資金收集")

        candidates.append({
            "code": code,
            "name": q["name"],
            "price": price,
            "lot_size": lot,
            "entry_fee": round(entry_fee, 0),
            "buy_range": f"${buy_low} - ${buy_high}",
            "target_price": target_price,
            "expected_gain_pct": expected_gain_pct,
            "stop_loss": stop_loss,
            "turnover_m": round(turnover_m, 2),
            "div_yield": q["div_yield"],
            "tags": reason_tags,
            "reason": f"現價處於52週區間 {int(pos_in_52w*100)}% 位置，日成交僅 {round(turnover_m, 1)}M 屬冷門股，每手入場約 ${int(entry_fee):,}，博反彈至 ${target_price}（+{expected_gain_pct}%）離場。",
            "_score": score
        })

    # 按綜合評分排序，取前 12 隻供網頁展示
    candidates.sort(key=lambda x: x["_score"], reverse=True)
    for c in candidates:
        del c["_score"]
    return candidates[:12]

def build_dividend_portfolios(quotes):
    """計算高息組合最新入場費與全年預計收息"""
    portfolios = []
    for pf in DIVIDEND_PORTFOLIOS_CONFIG:
        enriched_items = []
        total_entry = 0.0
        total_annual_div = 0.0
        for item in pf["items"]:
            code = item["code"]
            q = quotes.get(code)
            price = q["price"] if q else 10.0
            div_yield = q["div_yield"] if (q and q["div_yield"] > 0) else 6.5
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
        WATCHLIST_CODES +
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
    print(f"Successfully updated data.json at {now_hk} with {len(daily_picks)} picks.")

if __name__ == "__main__":
    main()
