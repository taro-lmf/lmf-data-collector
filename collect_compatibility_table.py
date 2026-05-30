import argparse
from pathlib import Path

import requests
from bs4 import BeautifulSoup
import pandas as pd


def get_args():
    parser = argparse.ArgumentParser(description="LINEモンスターファームの相性表データをWebから取得するスクリプト")

    parser.add_argument(
        "--url",
        type=str,
        default="https://fielia-games.sakura.ne.jp/lmf/pages/quick-table.php",
        help="データを取得するURL"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="./",
        help="取得した相性表のCSVファイルの出力先ディレクトリ"
    )
    
    return parser.parse_args()


def main(args: argparse.Namespace):
    print(f"🚀 URLにアクセス中: {args.url}")
    
    # 1. requestsでHTMLソースを1発取得
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        response = requests.get(args.url, headers=headers)
        response.encoding = "utf-8"
        if response.status_code != 200:
            print(f"❌ アクセス失敗 (Status: {response.status_code})")
            return
    except Exception as e:
        print(f"❌ 通信エラーが発生しました: {e}")
        return

    # 2. BeautifulSoup4でパース
    soup = BeautifulSoup(response.text, "html.parser")
    
    # 🔍 ターゲットとなるIDと、出力するCSV名のマッピング
    target_tabs = {
        "tab-main_hosei": "メイン補正",
        "tab-sub_hosei": "サブ補正",
        "tab-main": "メイン",
        "tab-sub": "サブ"
    }
    
    target_tabs_names = ", ".join(target_tabs.values())
    
    print(f"{target_tabs_names}のテーブルを検出、解析を開始します...")
    
    for target_id, target_label in target_tabs.items():
        wrapper = soup.find("div", attrs={"class": "table-wrapper", "id": target_id})
        
        if not wrapper:
            print(f"⚠️ 警告: id='{target_id}' ({target_label}) がHTML内に見つかりませんでした。")
            continue
            
        table = wrapper.find("table", class_="match-table2")
        if not table:
            print(f"⚠️ {target_label} のテーブル要素が見つかりませんでした。")
            continue
            
        # 横軸（ヘッダー：種族名）の取得
        headers = [th.get_text(strip=True) for th in table.select("thead th")]
        columns = [h for h in headers if h and "子" not in h and "親" not in h]
        
        matrix_dict = {}
        rows = table.select("tbody tr")
        
        # 縦軸とマトリクス数値の取得
        for row in rows:
            # 行の最初のセル（th）が縦軸の種族名
            row_th = row.select_one("th")
            if not row_th:
                continue

            # 行の種族名と、各セルの値を取得
            row_species = row_th.get_text(strip=True)
            cell_values = [td.get_text(strip=True) for td in row.select("td")]

            if not row_species or  len(cell_values) != len(columns):
                print(f"⚠️ {target_label} の行データに不整合があります。行: '{row_species}', 列数: {len(cell_values)}, 期待列数: {len(columns)}")
                continue
            
            matrix_dict[row_species] = {}
            for col_species, val in zip(columns, cell_values):
                matrix_dict[row_species][col_species] = val
                    
        # CSVへの書き出し（DataFrame化）
        if matrix_dict:
            df = pd.DataFrame.from_dict(matrix_dict, orient='index', columns=columns)
            df = df.reindex(index=columns) # 縦横の並びを完全一致させる
            
            # 出力ディレクトリの作成とCSV保存
            output_dir = Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_csv_path = output_dir / f"相性表_{target_label}.csv"
            df.to_csv(output_csv_path, encoding="utf-8-sig")
            
            # 左上のマス
            # first_val = matrix_dict[columns[0]][columns[0]]
            
            print(f"✨ 成功！【{target_label}】データを {output_csv_path} に保存しました。")
            
    print("\n🎉 すべての処理が完了しました！")

if __name__ == "__main__":
    args = get_args()
    main(args)