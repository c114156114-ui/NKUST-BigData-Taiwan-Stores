
import os
import platform
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px


class ChartVisualizer:
    """資料視覺化類別：產出統計圖與互動式圖表"""

    def __init__(self, output_dir="outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self._set_chinese_font()

    def _set_chinese_font(self):
        """設定中文字型"""
        system = platform.system()

        if system == "Windows":
            plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "SimHei"]
        elif system == "Darwin":
            plt.rcParams["font.sans-serif"] = ["PingFang TC", "Arial Unicode MS"]

        plt.rcParams["axes.unicode_minus"] = False

    # 圖表 1：各行政區超商總數排行
    def plot_district_stores_bar(self, df_merged):
        df = df_merged.copy()
        df["行政區"] = df["city"] + " " + df["district"]

        df_sorted = df.sort_values(
            "store_total", ascending=False
        ).head(20)

        plt.figure(figsize=(10, 8))
        sns.barplot(
            data=df_sorted,
            x="store_total",
            y="行政區",
            color="steelblue"
        )

        plt.title("全台超商數量前20名行政區", fontsize=14)
        plt.xlabel("超商門市數量（間）")
        plt.ylabel("縣市及行政區")
        plt.tight_layout()

        save_path = os.path.join(
            self.output_dir, "1_district_store_count.png"
        )
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出：{save_path}")

    # 圖表 2：人口與超商指標相關性熱力圖
    def plot_population_correlation(self, df_merged):
        cols = [
            "total_pop",
            "pop_density",
            "store_total",
            "people_per_store",
            "store_density",
            "stores_per_10000"
        ]

        corr = df_merged[cols].corr(numeric_only=True)

        plt.figure(figsize=(9, 7))
        sns.heatmap(
            corr,
            annot=True,
            cmap="coolwarm",
            fmt=".2f",
            linewidths=0.5
        )

        plt.title("人口與超商相關指標相關係數熱力圖")
        plt.tight_layout()

        save_path = os.path.join(
            self.output_dir, "2_correlation_heatmap.png"
        )
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出：{save_path}")

    # 圖表 3：人口密度與超商數量互動式氣泡圖
    def plot_interactive_bubble(self, df_merged):
        df = df_merged.copy()
        df["行政區"] = df["city"] + " " + df["district"]

        fig = px.scatter(
            df,
            x="pop_density",
            y="store_total",
            size="total_pop",
            color="city",
            hover_name="行政區",
            hover_data=[
                "total_pop",
                "people_per_store",
                "competition_level"
            ],
            title="台灣各行政區人口密度與超商數量分析",
            labels={
                "pop_density": "人口密度（人/平方公里）",
                "store_total": "超商總數（間）",
                "city": "縣市",
                "total_pop": "總人口數",
                "people_per_store": "平均每店服務人數",
                "competition_level": "供給程度"
            }
        )

        html_path = os.path.join(
            self.output_dir, "3_interactive_store_analysis.html"
        )
        fig.write_html(html_path)
        print(f"[Visualizer] 已輸出：{html_path}")

    # 圖表 4：四大超商品牌總數比較
    def plot_brand_comparison(self, df_merged):
        brand_cols = [
            "7-ELEVEN",
            "全家",
            "萊爾富",
            "OKmart"
        ]

        brand_data = df_merged[brand_cols].sum().reset_index()
        brand_data.columns = ["品牌", "門市數量"]

        plt.figure(figsize=(8, 5))
        sns.barplot(
            data=brand_data,
            x="品牌",
            y="門市數量",
            hue="品牌",
            palette="viridis",
            legend=False
        )

        plt.title("台灣四大超商品牌門市數量比較")
        plt.xlabel("超商品牌")
        plt.ylabel("門市數量（間）")
        plt.tight_layout()

        save_path = os.path.join(
            self.output_dir, "4_brand_comparison.png"
        )
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出：{save_path}")

    # 圖表 5：各行政區每萬人超商數量
    def plot_store_supply(self, df_merged):
        df = df_merged.copy()
        df["行政區"] = df["city"] + " " + df["district"]

        df_sorted = df.sort_values(
            "stores_per_10000", ascending=False
        ).head(20)

        plt.figure(figsize=(10, 8))
        sns.barplot(
            data=df_sorted,
            x="stores_per_10000",
            y="行政區",
            color="darkseagreen"
        )

        plt.title("各行政區每萬人超商數量前20名")
        plt.xlabel("每萬人超商數量（間）")
        plt.ylabel("縣市及行政區")
        plt.tight_layout()

        save_path = os.path.join(
            self.output_dir, "5_store_supply_per_10000.png"
        )
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出：{save_path}")

    # 圖表 6：四大品牌行政區分布互動圖
    def plot_interactive_brand(self, df_merged):
        brand_cols = [
            "7-ELEVEN",
            "全家",
            "萊爾富",
            "OKmart"
        ]

        df = df_merged.copy()
        df["行政區"] = df["city"] + " " + df["district"]

        # 取超商總數前30名的行政區
        df = df.sort_values(
            "store_total", ascending=False
        ).head(30)

        # 將品牌資料轉換成適合繪圖的格式
        brand_data = df.melt(
            id_vars=["city", "district", "行政區"],
            value_vars=brand_cols,
            var_name="品牌",
            value_name="門市數量"
        )

        fig = px.bar(
            brand_data,
            x="行政區",
            y="門市數量",
            color="品牌",
            barmode="group",
            hover_data=["city", "district"],
            title="各行政區四大超商品牌分布比較",
            labels={
                "行政區": "縣市及行政區",
                "門市數量": "門市數量（間）",
                "品牌": "超商品牌"
            }
        )

        fig.update_layout(
            xaxis_tickangle=-45
        )

        html_path = os.path.join(
            self.output_dir, "6_interactive_brand_comparison.html"
        )
        fig.write_html(html_path)
        print(f"[Visualizer] 已輸出：{html_path}")
