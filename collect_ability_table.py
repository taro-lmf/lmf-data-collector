import argparse
from pathlib import Path

import requests
from bs4 import BeautifulSoup
import pandas as pd


def get_args():
    parser = argparse.ArgumentParser(description="LINEモンスターファームの能力データをWebから取得するスクリプト")

    parser.add_argument(
        "--url",
        type=str,
        default="https://gamewith.jp/monsterfarm-line/article/show/396358",
        help="データを取得するURL"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="./",
        help="取得した能力データのCSVファイルの出力先ディレクトリ"
    )
    
    return parser.parse_args()


def main(args: argparse.Namespace):
    print(f"URLにアクセス中: {args.url}")
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    response = requests.get(args.url, headers=headers)
    response.encoding = "utf-8"
    
    soup = BeautifulSoup(response.text, "html.parser")
    
    # 💡 1. ターゲットとなるテーブル要素の探索条件を変更
    wrapper = soup.find(class_="monfar_hiden") or soup.find(class_="w-instant-database-list")
    if not wrapper or not wrapper.find("table"):
        print("❌ 対象のテーブルが見つかりません。")
        return
        
    # テーブル要素を取得
    wrapper = soup.find(class_="monfar_assist_table") or soup.find(class_="w-instant-database-list")
    table = wrapper.find("table")
    rows = table.find_all("tr")
    
    extracted_data = []
    
    for row in rows:
        if not row.has_attr("data-col1"):
            continue

        # ① 1列目：能力名/効果
        name_td = row.find_all("td")[0]
        for hr in name_td.find_all("hr"):
            hr.replace_with("\n")
        ability_name_and_effect = name_td.get_text()
        
        # 能力名と効果を分割（改行で区切る）
        if "\n" in ability_name_and_effect:
            ability_name, effect = map(str.strip, ability_name_and_effect.split("\n", 1))
        else:
            ability_name = ability_name_and_effect
            effect = ""

        # ② 2列目：総合点
        total_score = row.get("data-col2", "").strip()

        # ③ 3列目：点数効率
        efficiency = row.get("data-col3", "").strip()

        # 配列に格納
        extracted_data.append([ability_name, effect, total_score, efficiency])

    # 💡 3. CSVへの保存ロジックをリスト型対応に変更
    if extracted_data:
        df = pd.DataFrame(extracted_data, columns=["能力名", "効果", "総合点", "点数効率"])
        filename = "能力リスト.csv"
        df.to_csv(filename, encoding="utf-8-sig", index=False)
        print(f"✨ 成功！ {len(extracted_data)} 件を {filename} に保存しました。")

if __name__ == "__main__":
    args = get_args()
    main(args)