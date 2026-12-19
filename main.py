from crawler import StoreCrawler
from processor import DataProcessor, DatabaseManager
from visualizer import ChartVisualizer


def run_pipeline():
    """執行完整大數據倉儲分析流程"""
    print("=" * 55)
    print("   台灣便利商店與人口結構關聯分析系統 — 啟動執行")
    print("=" * 55)

    # 步驟 1：資料擷取（呼叫副程式 crawler.py）
    crawler = StoreCrawler(raw_dir="data/raw")
    df_stores = crawler.fetch_convenience_stores(use_mock_if_blocked=True)
    df_pop = crawler.fetch_population_data()

    # 步驟 2：資料清洗與統計運算（呼叫副程式 processor.py）
    processor = DataProcessor(processed_dir="data/processed")
    df_stores_clean, df_pop_clean, df_merged = processor.clean_and_merge(df_stores, df_pop)

    # 步驟 3：SQLite3 資料庫儲存與 SQL 查詢驗證（加分項目 1）
    db_manager = DatabaseManager(db_path="data/taiwan_stores.db")
    db_manager.save_to_sqlite(df_stores_clean, df_pop_clean, df_merged)
    db_manager.query_city_summary()

    # 步驟 4：視覺化報表與互動圖表輸出（呼叫副程式 visualizer.py + 加分項目 3）
    visualizer = ChartVisualizer(output_dir="outputs")
    visualizer.plot_district_stores_bar(df_merged)
    visualizer.plot_population_correlation(df_merged)
    visualizer.plot_interactive_bubble(df_merged)
    visualizer.plot_brand_comparison(df_merged)
    visualizer.plot_store_supply(df_merged)
    visualizer.plot_interactive_brand(df_merged)

    print("\n" + "=" * 55)
    print("   所有流程執行完畢！請至 data/ 與 outputs/ 檢視成果。")
    print("=" * 55)


if __name__ == "__main__":
    run_pipeline()
