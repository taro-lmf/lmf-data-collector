import argparse
from pathlib import Path

import requests
from bs4 import BeautifulSoup
import pandas as pd


def get_args():
    parser = argparse.ArgumentParser(description="LINEモンスターファームの秘伝効果データをWebから取得するスクリプト")

    parser.add_argument(
        "--url",
        type=str,
        default="https://gamewith.jp/monsterfarm-line/article/show/395864",
        help="データを取得するURL"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="./",
        help="取得した秘伝効果のCSVファイルの出力先ディレクトリ"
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
        
    table = wrapper.find("table")
    extracted_data = []
    rows = table.find_all("tr")
    
    # 💡 2. データ構造をマトリクス（辞書）からリスト（配列）に変更
    csv_headers = ["秘伝名", "効果", "付与条件", "おすすめ度"]
    
    for row in rows:
        # data-col1 属性を持つデータ行だけをループ処理
        if not row.has_attr("data-col1"):
            continue
            
        # ─── 各列の抽出ロジック ───
        # ① 秘伝名
        hiden_name = row.get("data-col1", "").strip()
        
        # ② 効果/付与条件（<br> や <hr> を本物の改行コードに変換）
        effect_td = row.find_all("td")[1] if len(row.find_all("td")) > 1 else None
        if effect_td:
            for br in effect_td.find_all(["br"]):
                br.replace_with("\n")
            for hr in effect_td.find_all("hr"):
                hr.replace_with("\n")
            effect_text_and_conditions = effect_td.get_text()
        else:
            effect_text_and_conditions = row.get("data-col2", "").strip()

        # 効果と付与条件を分割（改行で区切る）
        if "\n【付与条件】\n" in effect_text_and_conditions:
            effect_text, effect_condition = map(str.strip, effect_text_and_conditions.split("\n【付与条件】\n", 1))
        else:
            effect_text = effect_text_and_conditions
            effect_condition = ""


        # ③ おすすめ度（imgタグの alt属性 からランクを抜き出す）
        recommend_td = row.find_all("td")[2] if len(row.find_all("td")) > 2 else None
        rank_text = ""
        if recommend_td:
            img = recommend_td.find("img")
            if img and img.has_attr("alt"):
                rank_text = img["alt"]
            else:
                noscript = recommend_td.find("noscript")
                if noscript and noscript.find("img") and noscript.find("img").has_attr("alt"):
                    rank_text = noscript.find("img")["alt"]
                        
        # 1行ずつのデータを辞書形式で追加
        extracted_data.append({
            "秘伝名": hiden_name,
            "効果": effect_text,
            "付与条件": effect_condition,
            "おすすめ度": rank_text
        })

    # 💡 3. CSVへの保存ロジックをリスト型対応に変更
    if extracted_data:
        df = pd.DataFrame(extracted_data, columns=csv_headers)
        filename = "秘伝効果一覧表.csv"
        df.to_csv(filename, encoding="utf-8-sig", index=False)
        print(f"✨ 成功！ {len(extracted_data)} 件を {filename} に保存しました。")

if __name__ == "__main__":
    args = get_args()
    main(args)