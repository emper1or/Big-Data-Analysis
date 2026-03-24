import warnings

import dash
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from clickhouse_driver import Client
from dash import Input, Output, dcc, html

warnings.filterwarnings("ignore")

# Инициализация приложения
app = dash.Dash(__name__)
app.title = "UK Property Price Analytics"


# Подключение к ClickHouse
def get_clickhouse_client():
    return Client(
        host="localhost", port=9000, user="default", password="1", database="uk"
    )


# Функции для получения данных
def get_avg_price_by_year():
    """1. Средняя стоимость жилья за каждый год"""
    client = get_clickhouse_client()
    query = """
    SELECT
        toYear(date) AS year,
        round(avg(price), 2) AS avg_price
    FROM uk.uk_price_paid
    GROUP BY year
    ORDER BY year
    """
    result = client.execute(query)
    return pd.DataFrame(result, columns=["year", "avg_price"])


def get_london_districts():
    """2. Самые дорогие районы в Лондоне"""
    client = get_clickhouse_client()
    query = """
    SELECT
        district,
        round(avg(price), 2) AS avg_price,
        count() as transactions
    FROM uk.uk_price_paid
    WHERE town = 'LONDON'
    GROUP BY district
    ORDER BY avg_price ASC
    LIMIT 20
    """
    result = client.execute(query)
    return pd.DataFrame(result, columns=["district", "avg_price", "transactions"])


def get_districts_per_city():
    """4. Количество районов в каждом городе"""
    client = get_clickhouse_client()
    query = """
    SELECT
        town,
        uniq(district) AS count_districts
    FROM uk.uk_price_paid
    GROUP BY town
    ORDER BY count_districts DESC
    LIMIT 15
    """
    result = client.execute(query)
    return pd.DataFrame(result, columns=["town", "count_districts"])


def get_price_diff_from_avg():
    """5. Разница цены со средней за последний год"""
    client = get_clickhouse_client()
    query = """
    WITH
        (SELECT max(toYear(date)) FROM uk.uk_price_paid) AS last_year
    SELECT
        district,
        round(avg(price), 2) AS avg_price,
        round(avg(price) - (SELECT avg(price) FROM uk.uk_price_paid WHERE toYear(date) = last_year AND type = 'flat'), 2) AS diff_from_avg,
        count() as transactions
    FROM uk.uk_price_paid
    WHERE toYear(date) = last_year
      AND type = 'flat'
      AND district != ''
    GROUP BY district
    HAVING transactions >= 10
    ORDER BY diff_from_avg DESC
    LIMIT 20
    """
    result = client.execute(query)
    return pd.DataFrame(
        result, columns=["district", "avg_price", "diff_from_avg", "transactions"]
    )


def get_cities_data():
    """6. Города для карты"""
    client = get_clickhouse_client()
    query = """
    SELECT
        town,
        county,
        round(avg(price), 2) AS avg_price,
        count() as transactions,
        toFloat64(count()) as size_metric
    FROM uk.uk_price_paid
    WHERE town != '' AND town NOT IN ('LONDON', '')
    GROUP BY town, county
    HAVING transactions >= 100
    ORDER BY transactions DESC
    LIMIT 50
    """
    result = client.execute(query)
    return pd.DataFrame(
        result, columns=["town", "county", "avg_price", "transactions", "size_metric"]
    )


# Создание визуализаций
def create_year_trend_chart(df):
    """График средней цены по годам"""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["year"],
            y=df["avg_price"],
            mode="lines+markers",
            name="Средняя цена",
            line=dict(color="#1f77b4", width=3),
            marker=dict(size=8),
        )
    )
    fig.update_layout(
        title="📈 Динамика средней стоимости жилья по годам",
        xaxis_title="Год",
        yaxis_title="Средняя цена (£)",
        hovermode="x unified",
        template="plotly_white",
        height=400,
    )
    return fig


def create_london_districts_chart(df):
    """График районов Лондона"""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["avg_price"],
            y=df["district"],
            orientation="h",
            marker=dict(color=df["avg_price"], colorscale="Viridis", showscale=True),
            name="Районы",
        )
    )
    fig.update_layout(
        title="🏙️ Самые дорогие районы Лондона",
        xaxis_title="Средняя цена (£)",
        yaxis_title="Район",
        template="plotly_white",
        height=600,
    )
    return fig


def create_districts_count_chart(df):
    """График количества районов в городах"""
    fig = px.bar(
        df,
        x="town",
        y="count_districts",
        title="🏘️ Количество районов в городах",
        labels={"town": "Город", "count_districts": "Количество районов"},
        color="count_districts",
        color_continuous_scale="Blues",
    )
    fig.update_layout(template="plotly_white", height=400, xaxis_tickangle=-45)
    return fig


def create_price_diff_chart(df):
    """График разницы цен от средней"""
    colors = ["green" if x > 0 else "red" for x in df["diff_from_avg"]]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["district"],
            y=df["diff_from_avg"],
            marker_color=colors,
            name="Разница от средней",
        )
    )
    fig.update_layout(
        title="💷 Разница цены квартир со средней (последний год)",
        xaxis_title="Район",
        yaxis_title="Разница (£)",
        template="plotly_white",
        height=500,
        xaxis_tickangle=-45,
    )
    return fig


def create_map_chart(df):
    """Карта городов (bubble chart)"""
    fig = px.scatter(
        df,
        x="transactions",
        y="avg_price",
        size="size_metric",
        hover_name="town",
        hover_data={"county": True, "size_metric": False},
        title="🗺️ Города Великобритании (размер = количество транзакций)",
        labels={
            "transactions": "Количество транзакций",
            "avg_price": "Средняя цена (£)",
        },
        size_max=60,
        color="avg_price",
        color_continuous_scale="Plasma",
    )
    fig.update_layout(template="plotly_white", height=500)
    return fig


# Layout приложения
app.layout = html.Div(
    [
        # Скрытый компонент для инициализации callback-ов
        dcc.Store(id="init-store", data="initialized"),
        # Заголовок
        html.Div(
            [
                html.H1(
                    "🏠 Analytics Dashboard: UK Property Prices",
                    style={
                        "textAlign": "center",
                        "color": "#2c3e50",
                        "marginBottom": "10px",
                    },
                ),
                html.P(
                    "Интерактивная аналитика рынка недвижимости Великобритании",
                    style={
                        "textAlign": "center",
                        "color": "#7f8c8d",
                        "fontSize": "18px",
                    },
                ),
            ],
            style={"padding": "20px", "backgroundColor": "#ecf0f1"},
        ),
        # Графики в 2 колонки
        html.Div(
            [
                # Средняя цена по годам
                html.Div(
                    [dcc.Graph(id="year-trend-chart")],
                    style={
                        "width": "48%",
                        "display": "inline-block",
                        "padding": "10px",
                    },
                ),
                # Районы Лондона
                html.Div(
                    [dcc.Graph(id="london-districts-chart")],
                    style={
                        "width": "48%",
                        "display": "inline-block",
                        "padding": "10px",
                    },
                ),
            ]
        ),
        # Вторая строка графиков
        html.Div(
            [
                # Количество районов
                html.Div(
                    [dcc.Graph(id="districts-count-chart")],
                    style={
                        "width": "48%",
                        "display": "inline-block",
                        "padding": "10px",
                    },
                ),
                # Разница цен
                html.Div(
                    [dcc.Graph(id="price-diff-chart")],
                    style={
                        "width": "48%",
                        "display": "inline-block",
                        "padding": "10px",
                    },
                ),
            ]
        ),
        # Карта
        html.Div([dcc.Graph(id="map-chart")], style={"padding": "20px"}),
        # Футер
        html.Div(
            [
                html.P(
                    "ClickHouse Analytics Dashboard | Практическая работа №6",
                    style={
                        "textAlign": "center",
                        "color": "#7f8c8d",
                        "padding": "20px",
                    },
                )
            ]
        ),
    ],
    style={"fontFamily": "Arial, sans-serif", "backgroundColor": "#f5f6fa"},
)


# Callbacks для обновления графиков
@app.callback(Output("year-trend-chart", "figure"), Input("init-store", "data"))
def update_year_trend(_):
    df = get_avg_price_by_year()
    return create_year_trend_chart(df)


@app.callback(Output("london-districts-chart", "figure"), Input("init-store", "data"))
def update_london_districts(_):
    df = get_london_districts()
    return create_london_districts_chart(df)


@app.callback(Output("districts-count-chart", "figure"), Input("init-store", "data"))
def update_districts_count(_):
    df = get_districts_per_city()
    return create_districts_count_chart(df)


@app.callback(Output("price-diff-chart", "figure"), Input("init-store", "data"))
def update_price_diff(_):
    df = get_price_diff_from_avg()
    return create_price_diff_chart(df)


@app.callback(Output("map-chart", "figure"), Input("init-store", "data"))
def update_map(_):
    df = get_cities_data()
    return create_map_chart(df)


# Запуск приложения
if __name__ == "__main__":
    print("🚀 Запуск Dash приложения...")
    print("📊 Откройте http://127.0.0.1:8050 в браузере")
    app.run(debug=True, host="127.0.0.1", port=8050)
