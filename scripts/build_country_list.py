#!/usr/bin/env python3
"""Build developing-countries.qmd / .ja.qmd from the saved snapshot.

Usage:
  python3 scripts/build_country_list.py           # regenerate pages from the CSV
  python3 scripts/build_country_list.py --fetch   # rebuild the CSV from the World Bank API

The list of countries eligible for the developing-country fee is a fixed
snapshot of the World Bank classification (fiscal year 2027, as of
SNAPSHOT_DATE), stored in data/developing-countries.csv. It is deliberately NOT
updated when the World Bank changes its classifications. The snapshot was
verified against the World Bank country-classification web page.

Only use --fetch to fix an error or if the organizers decide to adopt a newer
classification (then also change SNAPSHOT_DATE and the fiscal year in the text).
Low, Lower middle, and Upper middle income economies are included.
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "developing-countries.csv"
URL = "https://api.worldbank.org/v2/country?format=json&per_page=400"
SNAPSHOT_DATE = "2026-12-21"
GROUPS = ["Low income", "Lower middle income", "Upper middle income"]
GROUP_JA = {"Low income": "低所得国",
            "Lower middle income": "低中所得国",
            "Upper middle income": "高中所得国"}

# English display names where they differ from the World Bank API's.
EN = {
    "COD": "Congo, Democratic Republic of the", "COG": "Congo, Republic of the",
    "GMB": "Gambia", "PRK": "Korea, Democratic People's Republic of",
    "SOM": "Somalia", "SYR": "Syria", "YEM": "Yemen", "EGY": "Egypt",
    "IRN": "Iran", "KGZ": "Kyrgyzstan", "LAO": "Laos",
    "FSM": "Micronesia, Federated States of", "VEN": "Venezuela",
    "LCA": "Saint Lucia", "VCT": "Saint Vincent and the Grenadines",
    "CIV": "Côte d'Ivoire", "TUR": "Türkiye", "VNM": "Vietnam",
    "STP": "São Tomé and Príncipe", "MDA": "Moldova",
}

JA = dict(
    AFG="アフガニスタン", BDI="ブルンジ", BFA="ブルキナファソ", CAF="中央アフリカ共和国",
    COD="コンゴ民主共和国", ERI="エリトリア", ETH="エチオピア", GMB="ガンビア",
    GNB="ギニアビサウ", LBR="リベリア", MDG="マダガスカル", MLI="マリ",
    MOZ="モザンビーク", MWI="マラウイ", NER="ニジェール", PRK="朝鮮民主主義人民共和国（北朝鮮）",
    RWA="ルワンダ", SDN="スーダン", SLE="シエラレオネ", SOM="ソマリア", SSD="南スーダン",
    SYR="シリア", TCD="チャド", UGA="ウガンダ", YEM="イエメン",
    AGO="アンゴラ", BEN="ベナン", BGD="バングラデシュ", BOL="ボリビア", BTN="ブータン",
    CIV="コートジボワール", CMR="カメルーン", COG="コンゴ共和国", COM="コモロ", DJI="ジブチ",
    EGY="エジプト", GHA="ガーナ", GIN="ギニア", HND="ホンジュラス", HTI="ハイチ",
    IND="インド", KEN="ケニア", KGZ="キルギス", KHM="カンボジア", KIR="キリバス",
    LAO="ラオス", LBN="レバノン", LSO="レソト", MAR="モロッコ", MMR="ミャンマー",
    MRT="モーリタニア", NAM="ナミビア", NGA="ナイジェリア", NIC="ニカラグア", NPL="ネパール",
    PAK="パキスタン", PNG="パプアニューギニア", PSE="ヨルダン川西岸・ガザ", SEN="セネガル",
    SLB="ソロモン諸島", STP="サントメ・プリンシペ", SWZ="エスワティニ", TGO="トーゴ",
    TJK="タジキスタン", TLS="東ティモール", TUN="チュニジア", TZA="タンザニア",
    UZB="ウズベキスタン", VEN="ベネズエラ", VUT="バヌアツ", ZMB="ザンビア", ZWE="ジンバブエ",
    ALB="アルバニア", ARG="アルゼンチン", ARM="アルメニア", AZE="アゼルバイジャン",
    BIH="ボスニア・ヘルツェゴビナ", BLR="ベラルーシ", BLZ="ベリーズ", BRA="ブラジル",
    BWA="ボツワナ", CHN="中国", COL="コロンビア", CPV="カーボベルデ", CUB="キューバ",
    DMA="ドミニカ国", DOM="ドミニカ共和国", DZA="アルジェリア", ECU="エクアドル", FJI="フィジー",
    FSM="ミクロネシア連邦", GAB="ガボン", GEO="ジョージア", GNQ="赤道ギニア", GRD="グレナダ",
    GTM="グアテマラ", IDN="インドネシア", IRN="イラン", IRQ="イラク", JAM="ジャマイカ",
    JOR="ヨルダン", KAZ="カザフスタン", LBY="リビア", LCA="セントルシア", LKA="スリランカ",
    MDA="モルドバ", MDV="モルディブ", MEX="メキシコ", MHL="マーシャル諸島", MKD="北マケドニア",
    MNE="モンテネグロ", MNG="モンゴル", MUS="モーリシャス", MYS="マレーシア", PER="ペルー",
    PHL="フィリピン", PRY="パラグアイ", SLV="エルサルバドル", SRB="セルビア", SUR="スリナム",
    THA="タイ", TKM="トルクメニスタン", TON="トンガ", TUR="トルコ", TUV="ツバル",
    UKR="ウクライナ", VCT="セントビンセント・グレナディーン", VNM="ベトナム", WSM="サモア",
    XKX="コソボ", ZAF="南アフリカ",
)


def fetch_snapshot():
    """Rebuild the CSV from the World Bank API."""
    with urllib.request.urlopen(URL) as r:
        data = json.load(r)[1]
    rows = [(c["id"], EN.get(c["id"], c["name"]), c["incomeLevel"]["value"])
            for c in data
            if c["region"]["value"] != "Aggregates"
            and c["incomeLevel"]["value"] in GROUPS]
    missing = [i for i, _, _ in rows if i not in JA]
    if missing:
        raise SystemExit(f"Add Japanese names for: {missing}")
    rows.sort(key=lambda r: r[1])
    CSV_PATH.parent.mkdir(exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["iso3", "name_en", "name_ja", "income_group", "snapshot_date"])
        for i, n, g in rows:
            w.writerow([i, n, JA[i], g, SNAPSHOT_DATE])
    print(f"{len(rows)} countries saved to {CSV_PATH}")


def main():
    if "--fetch" in sys.argv:
        fetch_snapshot()
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = [(r["iso3"], r["name_en"], r["name_ja"], r["income_group"])
                for r in csv.DictReader(f)]
    today = SNAPSHOT_DATE

    en = ['---', 'title: "Countries Eligible for the Developing-Country Fee"', '---', '',
          'Participants from the following countries are eligible for the '
          '**developing-country** registration fee. These are the countries classified as '
          '"Low income", "Lower middle income", or "Upper middle income" by the '
          '[World Bank](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups).',
          '', 'Participants from countries and regions not listed here (for example, '
          'high-income economies such as Japan, Korea, and Taiwan) pay the regular fee.',
          '', f'This list is based on the World Bank classification for fiscal year 2027 '
          f'as of {today} ({len(rows)} countries and economies). It is a fixed list '
          'for this conference and will **not** change even if the World Bank later '
          'revises its classifications.', '',
          '[Back to Registration](registration.qmd)', '',
          '| Country / economy | World Bank income group |', '|---|---|']
    en += [f'| {n} | {g} |' for _, n, _, g in rows]
    open("developing-countries.qmd", "w").write("\n".join(en) + "\n")

    ja = ['---', 'title: "発展途上国料金の対象国一覧"', '---', '',
          '以下の国からの参加者は、**発展途上国**の参加費が適用されます。'
          '世界銀行が "Low income"、"Lower middle income"、"Upper middle income" に分類している国です'
          '（[世界銀行の国分類](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups)）。',
          '', '以下に掲載されていない国・地域（日本、韓国、台湾などの高所得国・地域）からの参加者は、一般の参加費となります。',
          '', f'このリストは、{today}時点の世界銀行の2027会計年度の分類に基づいています（{len(rows)}の国・地域）。'
          '本会議ではこのリストを固定して使用し、今後世界銀行の分類が変更されても、このリストは変更しません。', '',
          '[参加登録に戻る](registration.qmd)', '',
          '| 国・地域 | English | 世界銀行の所得分類 |', '|---|---|---|']
    ja += [f'| {ja} | {n} | {GROUP_JA[g]}（{g}） |' for _, n, ja, g in rows]
    open("developing-countries.ja.qmd", "w").write("\n".join(ja) + "\n")
    print(f"{len(rows)} countries written")


if __name__ == "__main__":
    main()
