import os
import platform
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px


class ChartVisualizer:
    """資料視覺化類別：產出 Matplotlib/Seaborn 統計圖與 Plotly 互動圖表"""

    def __init__(self, output_dir="outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self._set_chinese_font()

    def _set_chinese_font(self):
        """自動設定 Windows / Mac 繁體中文字型，避免圖表方框亂碼"""
        system = platform.system()
        if system == "Windows":
            plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "SimHei"]
        elif system == "Darwin":  # macOS
            plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "PingFang TC"]
        plt.rcParams["axes.unicode_minus"] = False

    def plot_district_stores_bar(self, df_merged):
        """圖表 1：各行政區超商總數長條圖（Seaborn）"""
        plt.figure(figsize=(8, 5))
        df_sorted = df_merged.sort_values("store_total", ascending=False)
        ax = sns.barplot(data=df_sorted, x="district", y="store_total", hue="city", palette="viridis")
        ax.set_title("各行政區便利商店總數比較", fontsize=14, fontweight="bold")
        ax.set_xlabel("行政區", fontsize=12)
        ax.set_ylabel("超商門市數量（間）", fontsize=12)
        plt.tight_layout()
        save_path = os.path.join(self.output_dir, "1_district_store_count.png")
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出長條圖：{save_path}")

    def plot_population_correlation(self, df_merged):
        """圖表 2：人口數、人口密度、高齡比例與超商數量相關係數熱力圖（Seaborn Heatmap）"""
        plt.figure(figsize=(7, 5))
        cols = ["total_pop", "pop_density", "elderly_ratio", "store_total", "people_per_store"]
        corr = df_merged[cols].corr()
        sns.heatmap(corr, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
        plt.title("人口結構與超商設點相關係數熱力圖", fontsize=13, fontweight="bold")
        plt.tight_layout()
        save_path = os.path.join(self.output_dir, "2_correlation_heatmap.png")
        plt.savefig(save_path, dpi=300)
        plt.close()
        print(f"[Visualizer] 已輸出熱力圖：{save_path}")

    def plot_interactive_bubble(self, df_merged):
        """加分圖表 3：Plotly 互動式氣泡散點圖（輸出獨立 HTML 檔）"""
        fig = px.scatter(
            df_merged,
            x="pop_density",
            y="store_total",
            size="total_pop",
            color="city",
            hover_name="district",
            hover_data=["total_pop", "people_per_store", "competition_level"],
            title="台灣各行政區人口密度 vs. 超商數量（互動式分析）",
            labels={
                "pop_density": "人口密度（人/平方公里）",
                "store_total": "超商總數（間）",
                "city": "縣市",
                "total_pop": "總人口數",
                "people_per_store": "平均每店服務人數",
                "competition_level": "競爭程度"
            }
        )
        html_path = os.path.join(self.output_dir, "3_interactive_store_analysis.html")
        fig.write_html(html_path)
        print(f"[Visualizer] 已輸出加分互動圖表：{html_path}")
