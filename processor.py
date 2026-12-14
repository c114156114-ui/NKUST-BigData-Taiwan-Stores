import os
import sqlite3
import pandas as pd


class DataProcessor:
    """資料清洗與特徵工程類別"""

    def __init__(self, processed_dir="data/processed"):
        self.processed_dir = processed_dir
        os.makedirs(self.processed_dir, exist_ok=True)

    def clean_and_merge(self, df_stores, df_pop):
        print("[Processor] 開始執行資料清洗與指標運算...")

        # 1. 複製原始資料，避免影響原始資料集
        df_stores = df_stores.copy()
        df_pop = df_pop.copy()

        # 2. 統一縣市與行政區名稱
        normalize_name = lambda x: str(x).strip().replace("台", "臺")

        for df in [df_stores, df_pop]:
            for col in ["city", "district"]:
                df[col] = df[col].apply(
                    lambda x: normalize_name(x) if pd.notna(x) else pd.NA
                )
                df[col] = df[col].replace("", pd.NA)

        # 3. 去除重複值與必要欄位的缺失值
        df_stores = df_stores.dropna(
            subset=["store_id", "brand", "city", "district"]
        )

        df_stores = df_stores.drop_duplicates(
            subset=["brand", "store_id"]
        )

        # 4. 統一數值資料格式
        numeric_cols = [
            "total_pop",
            "area_km2",
            "elderly_ratio"
        ]

        for col in numeric_cols:
            df_pop[col] = pd.to_numeric(
                df_pop[col].astype(str)
                .str.replace(",", "", regex=False)
                .str.replace("%", "", regex=False),
                errors="coerce"
            )

        df_pop = df_pop.dropna(
            subset=["city", "district", "total_pop"]
        )

        df_pop = df_pop[df_pop["total_pop"] >= 0]

        df_pop = df_pop.drop_duplicates(
            subset=["city", "district"]
        )

        # 處理座位欄位
        df_stores["has_seat"] = pd.to_numeric(
            df_stores["has_seat"], errors="coerce"
        )

        df_stores["has_seat"] = df_stores["has_seat"].where(
            df_stores["has_seat"].isin([0, 1])
        )

        # 5. 計算人口密度（人／平方公里）
        df_pop["pop_density"] = (
            df_pop["total_pop"] /
            df_pop["area_km2"].where(df_pop["area_km2"] > 0)
        ).round(1)

        # 6. 統計各行政區超商總數與座位門市數
        store_counts = (
            df_stores.groupby(["city", "district"])
            .agg(
                store_total=("store_id", "count"),
                seat_stores=("has_seat", "sum")
            )
            .reset_index()
        )

        # 7. 使用 Pivot Table 統計四大品牌門市數
        brand_pivot = pd.pivot_table(
            df_stores,
            index=["city", "district"],
            columns="brand",
            values="store_id",
            aggfunc="count",
            fill_value=0
        ).reset_index()

        brands = ["7-ELEVEN", "全家", "萊爾富", "OKmart"]

        # 確保四大品牌欄位皆存在
        for brand in brands:
            if brand not in brand_pivot.columns:
                brand_pivot[brand] = 0

        # 8. 合併人口資料與超商統計資料
        df_merged = pd.merge(
            df_pop,
            store_counts,
            on=["city", "district"],
            how="left"
        )

        df_merged = pd.merge(
            df_merged,
            brand_pivot,
            on=["city", "district"],
            how="left"
        )

        # 沒有門市紀錄的行政區暫記為 0
        count_cols = ["store_total", "seat_stores"] + brands

        df_merged[count_cols] = (
            df_merged[count_cols].fillna(0).astype(int)
        )

        # 9. 計算平均每間超商服務人數
        df_merged["people_per_store"] = (
            df_merged["total_pop"] /
            df_merged["store_total"].replace(0, float("nan"))
        ).round(0)

        # 10. 計算每平方公里超商數量
        df_merged["store_density"] = (
            df_merged["store_total"] /
            df_merged["area_km2"].where(
                df_merged["area_km2"] > 0
            )
        ).round(2)

        # 11. 計算每萬人擁有的超商數量
        df_merged["stores_per_10000"] = (
            df_merged["store_total"] /
            df_merged["total_pop"].replace(0, float("nan"))
            * 10000
        ).round(2)

        # 12. 依資料分布進行相對供給程度分級
        q1 = df_merged["people_per_store"].quantile(1 / 3)
        q2 = df_merged["people_per_store"].quantile(2 / 3)

        df_merged["competition_level"] = (
            df_merged["people_per_store"].apply(
                lambda p:
                "無門市紀錄" if pd.isna(p)
                else "供給程度相近" if q1 == q2
                else "相對高供給" if p <= q1
                else "相對中供給" if p <= q2
                else "相對低供給"
            )
        )

        # 13. 匯出清理後的超商資料
        df_stores.to_csv(
            os.path.join(
                self.processed_dir, "clean_stores.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        # 14. 匯出清理後的人口資料
        df_pop.to_csv(
            os.path.join(
                self.processed_dir, "clean_population.csv"
            ),
            index=False,
            encoding="utf-8-sig"
        )

        # 15. 匯出最終整合分析結果
        out_path = os.path.join(
            self.processed_dir, "district_analysis.csv"
        )

        df_merged.to_csv(
            out_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("[Processor] 資料清理與合併完成！")
        print(f"[Processor] 超商資料共 {len(df_stores)} 筆")
        print(f"[Processor] 人口資料共 {len(df_pop)} 筆")
        print(f"[Processor] 整合資料共 {len(df_merged)} 筆")
        print(f"[Processor] 分析結果已儲存至 {out_path}")

        print("\n[Processor] 行政區分析結果：")
        print(df_merged.to_string(index=False))

        return df_stores, df_pop, df_merged


class DatabaseManager:
    """SQLite3 資料庫管理類別"""

    def __init__(self, db_path="data/taiwan_stores.db"):
        self.db_path = db_path

        os.makedirs(
            os.path.dirname(db_path) or ".",
            exist_ok=True
        )

    def save_to_sqlite(self, df_stores, df_pop, df_merged):

        print(f"[Database] 正在寫入資料庫：{self.db_path}")

        with sqlite3.connect(self.db_path) as conn:

            # 建立超商門市資料表
            df_stores.to_sql(
                "stores",
                conn,
                if_exists="replace",
                index=False
            )

            # 建立人口統計資料表
            df_pop.to_sql(
                "population",
                conn,
                if_exists="replace",
                index=False
            )

            # 建立行政區整合分析資料表
            df_merged.to_sql(
                "district_summary",
                conn,
                if_exists="replace",
                index=False
            )

        print("[Database] 三張資料表寫入成功！")

    def query_city_summary(self):
        """查詢各縣市人口與超商分布統計"""

        # 先統計各行政區超商數量
        # 避免 JOIN 後人口被重複加總

        sql = """
        WITH store_counts AS (
            SELECT
                city,
                district,
                COUNT(store_id) AS store_total
            FROM stores
            GROUP BY city, district
        )
        SELECT
            p.city AS 縣市,
            SUM(p.total_pop) AS 總人口數,
            SUM(COALESCE(s.store_total, 0)) AS 超商總數,
            ROUND(
                SUM(p.total_pop) * 1.0 /
                NULLIF(SUM(s.store_total), 0), 0
            ) AS 平均每店服務人數
        FROM population p
        LEFT JOIN store_counts s
            ON p.city = s.city
            AND p.district = s.district
        GROUP BY p.city
        ORDER BY 超商總數 DESC;
        """

        with sqlite3.connect(self.db_path) as conn:
            df_sql_result = pd.read_sql_query(sql, conn)

        print("\n[Database] SQL 查詢結果（各縣市統計）：")
        print(df_sql_result.to_string(index=False))

        return df_sql_result
