import os
import sqlite3
import pandas as pd


class DataProcessor:
    """資料清洗與特徵工程類別：使用 Pandas 與 Lambda 進行資料標準化與指標計算"""

    def __init__(self, processed_dir="data/processed"):
        self.processed_dir = processed_dir
        os.makedirs(self.processed_dir, exist_ok=True)

    def clean_and_merge(self, df_stores, df_pop):
        print("[Processor] 開始執行資料清洗與指標運算...")

        # 1. 去除重複值與缺失值
        df_stores = df_stores.drop_duplicates(subset=["store_id"]).dropna(subset=["city", "district"])
        df_pop = df_pop.drop_duplicates(subset=["city", "district"]).dropna()

        # 2. 運用 lambda 運算式統一「台」與「臺」，確保跨表合併鍵值一致
        normalize_city = lambda x: str(x).strip().replace("台", "臺")
        df_stores["city"] = df_stores["city"].apply(normalize_city)
        df_pop["city"] = df_pop["city"].apply(normalize_city)

        # 3. 計算人口密度（人/平方公里）
        df_pop["pop_density"] = (df_pop["total_pop"] / df_pop["area_km2"]).round(1)

        # 4. 分組統計各行政區超商總數與四大品牌家數
        store_counts = (
            df_stores.groupby(["city", "district"])
            .agg(
                store_total=("store_id", "count"),
                seat_stores=("has_seat", "sum")
            )
            .reset_index()
        )

        # 長表轉寬表（計算各品牌數量）
        brand_pivot = (
            pd.pivot_table(
                df_stores,
                index=["city", "district"],
                columns="brand",
                values="store_id",
                aggfunc="count",
                fill_value=0
            )
            .reset_index()
        )

        # 5. 跨資料集整併（Merge）
        df_merged = pd.merge(df_pop, store_counts, on=["city", "district"], how="inner")
        df_merged = pd.merge(df_merged, brand_pivot, on=["city", "district"], how="left")

        # 6. 計算核心商業指標「平均每間超商服務人數」並用 lambda 進行市場飽和度分級
        df_merged["people_per_store"] = (df_merged["total_pop"] / df_merged["store_total"]).round(0)
        df_merged["competition_level"] = df_merged["people_per_store"].apply(
            lambda p: "高度飽和（競爭激烈）" if p < 50000 else ("中度競爭" if p < 100000 else "低度開發區")
        )

        # 匯出最終分析結果 CSV
        out_path = os.path.join(self.processed_dir, "district_analysis.csv")
        df_merged.to_csv(out_path, index=False, encoding="utf-8-sig")
        print(f"[Processor] 清洗與合併完成，結果已儲存至 {out_path}")
        return df_stores, df_pop, df_merged


class DatabaseManager:
    """SQLite3 資料庫管理類別（加分項目 1）：負責建表、寫入與 SQL 關聯查詢"""

    def __init__(self, db_path="data/taiwan_stores.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path

    def save_to_sqlite(self, df_stores, df_pop, df_merged):
        print(f"[Database] 正在寫入 SQLite3 資料庫：{self.db_path} ...")
        with sqlite3.connect(self.db_path) as conn:
            df_stores.to_sql("stores", conn, if_exists="replace", index=False)
            df_pop.to_sql("population", conn, if_exists="replace", index=False)
            df_merged.to_sql("district_summary", conn, if_exists="replace", index=False)
        print("[Database] 資料表 stores、population、district_summary 寫入成功！")

    def query_city_summary(self):
        """使用 SQL JOIN 與 GROUP BY 查詢各縣市超商密度統計"""
        sql = """
        SELECT 
            p.city AS 縣市,
            SUM(p.total_pop) AS 總人口數,
            COUNT(s.store_id) AS 超商總數,
            ROUND(CAST(SUM(p.total_pop) AS FLOAT) / COUNT(s.store_id), 0) AS 平均每店服務人數
        FROM population p
        JOIN stores s ON p.city = s.city AND p.district = s.district
        GROUP BY p.city
        ORDER BY 超商總數 DESC;
        """
        with sqlite3.connect(self.db_path) as conn:
            df_sql_result = pd.read_sql_query(sql, conn)
        print("\n[Database] SQL 查詢結果（各縣市統計）：")
        print(df_sql_result.to_string(index=False))
        return df_sql_result
