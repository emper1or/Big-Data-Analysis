import clickhouse_connect
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output
import warnings
warnings.filterwarnings('ignore')

# Параметры подключения
CLICKHOUSE_CONFIG = {
    'host': 'localhost',
    'port': 8123,
    'username': 'student',
    'password': '12345',
    'database': 'uk'
}

def get_client():
    """Создаёт новый клиент для каждого запроса (потокобезопасно)"""
    return clickhouse_connect.get_client(**CLICKHOUSE_CONFIG)

def query_to_df(client, query):
    """Конвертирует результат запроса в pandas DataFrame"""
    result = client.query(query)
    return pd.DataFrame(
        result.result_set,
        columns=result.column_names
    )

# Инициализация Dash приложения
app = Dash(__name__)
app.title = "UK Housing Price Dashboard"

# SQL запросы
queries = {
    # 1. Средняя стоимость жилья за каждый год
    'avg_price_year': """
        SELECT
            toYear(date) as year,
            ROUND(AVG(price), 2) as avg_price,
            COUNT() as transactions
        FROM uk_price_paid
        GROUP BY year
        ORDER BY year
    """,

    # 2. Самые дорогие районы в Лондоне (по возрастанию цены)
    'expensive_london_districts': """
        SELECT
            district,
            ROUND(AVG(price), 2) as avg_price,
            COUNT() as count
        FROM uk_price_paid
        WHERE town ILIKE '%london%'
        GROUP BY district
        ORDER BY avg_price ASC
        LIMIT 20
    """,

    # 3. Количество районов в каждом городе
    'districts_per_city': """
        SELECT
            town,
            COUNT(DISTINCT district) as district_count,
            COUNT() as total_transactions
        FROM uk_price_paid
        GROUP BY town
        ORDER BY district_count DESC
        LIMIT 30
    """,

    # 4. Разница цены со средней ценой за последний год для каждого района
    'price_diff_from_avg': """
        WITH last_year_avg AS (
            SELECT AVG(price) as avg_price
            FROM uk_price_paid
            WHERE date >= addYears(today(), -1)
        ),
        district_prices AS (
            SELECT
                district,
                town,
                ROUND(AVG(price), 2) as district_avg_price
            FROM uk_price_paid
            WHERE date >= addYears(today(), -1)
            GROUP BY district, town
        )
        SELECT
            district,
            town,
            district_avg_price,
            (SELECT avg_price FROM last_year_avg) as overall_avg,
            ROUND(district_avg_price - (SELECT avg_price FROM last_year_avg), 2) as price_diff,
            ROUND((district_avg_price - (SELECT avg_price FROM last_year_avg)) / (SELECT avg_price FROM last_year_avg) * 100, 2) as price_diff_percent
        FROM district_prices
        ORDER BY price_diff DESC
        LIMIT 25
    """,

    # 5. Города с координатами для карты (агрегированные данные)
    'cities_map_data': """
        SELECT
            town,
            county,
            ROUND(AVG(price), 2) as avg_price,
            COUNT() as transaction_count,
            COUNT(DISTINCT district) as districts
        FROM uk_price_paid
        GROUP BY town, county
        HAVING transaction_count >= 100
        ORDER BY transaction_count DESC
        LIMIT 100
    """
}

# Функции для получения данных
def get_avg_price_by_year():
    client = get_client()
    return query_to_df(client, queries['avg_price_year'])

def get_expensive_london_districts():
    client = get_client()
    return query_to_df(client, queries['expensive_london_districts'])

def get_districts_per_city():
    client = get_client()
    return query_to_df(client, queries['districts_per_city'])

def get_price_diff_from_avg():
    client = get_client()
    return query_to_df(client, queries['price_diff_from_avg'])

def get_cities_map_data():
    client = get_client()
    return query_to_df(client, queries['cities_map_data'])

# Создание дашборда
app.layout = html.Div([
    # Заголовок
    html.H1("🏠 UK Housing Price Dashboard",
            style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': 30}),

    # Первый ряд: Средняя цена по годам
    html.Div([
        html.H3("📈 Средняя стоимость жилья по годам",
                style={'textAlign': 'center', 'color': '#34495e'}),
        dcc.Graph(id='avg-price-year-chart')
    ], style={'marginBottom': 40, 'padding': '20px', 'backgroundColor': '#ecf0f1', 'borderRadius': '10px'}),

    # Второй ряд: Два графика
    html.Div([
        # Дорогие районы Лондона
        html.Div([
            html.H3("💰 Самые дорогие районы Лондона",
                    style={'textAlign': 'center', 'color': '#34495e'}),
            dcc.Graph(id='london-districts-chart')
        ], style={'width': '48%', 'display': 'inline-block', 'padding': '20px',
                  'backgroundColor': '#ecf0f1', 'borderRadius': '10px', 'marginRight': '2%'}),

        # Количество районов в городах
        html.Div([
            html.H3("🏙️ Количество районов в городах",
                    style={'textAlign': 'center', 'color': '#34495e'}),
            dcc.Graph(id='districts-city-chart')
        ], style={'width': '48%', 'display': 'inline-block', 'padding': '20px',
                  'backgroundColor': '#ecf0f1', 'borderRadius': '10px'})
    ], style={'marginBottom': 40}),

    # Третий ряд: Разница цен от средней
    html.Div([
        html.H3("📊 Разница цен районов от средней (последний год)",
                style={'textAlign': 'center', 'color': '#34495e'}),
        html.P("Положительные значения - дороже среднего, отрицательные - дешевле",
               style={'textAlign': 'center', 'color': '#7f8c8d'}),
        dcc.Graph(id='price-diff-chart')
    ], style={'marginBottom': 40, 'padding': '20px', 'backgroundColor': '#ecf0f1', 'borderRadius': '10px'}),

    # Четвертый ряд: Интерактивные элементы
    html.Div([
        html.H3("🔍 Интерактивная аналитика",
                style={'textAlign': 'center', 'color': '#34495e', 'marginBottom': 20}),

        html.Div([
            html.Div([
                html.Label("Выберите город:", style={'fontWeight': 'bold', 'marginBottom': 10}),
                dcc.Dropdown(id='city-dropdown', multi=False, placeholder="Выберите город...")
            ], style={'width': '48%', 'display': 'inline-block', 'marginRight': '2%'}),

            html.Div([
                html.Label("Выберите тип жилья:", style={'fontWeight': 'bold', 'marginBottom': 10}),
                dcc.Dropdown(id='property-type-dropdown',
                            options=[
                                {'label': 'Все типы', 'value': 'all'},
                                {'label': 'Terraced', 'value': 'terraced'},
                                {'label': 'Semi-detached', 'value': 'semi-detached'},
                                {'label': 'Detached', 'value': 'detached'},
                                {'label': 'Flat', 'value': 'flat'},
                                {'label': 'Other', 'value': 'other'}
                            ],
                            value='all')
            ], style={'width': '48%', 'display': 'inline-block'})
        ], style={'marginBottom': 20}),

        dcc.Graph(id='dynamic-analysis-chart')
    ], style={'padding': '20px', 'backgroundColor': '#ecf0f1', 'borderRadius': '10px', 'marginBottom': 40}),

    # Footer
    html.Footer([
        html.P("Dashboard created with Dash & Plotly | Data from ClickHouse UK Price Paid",
               style={'textAlign': 'center', 'color': '#7f8c8d', 'marginTop': 20})
    ])

], style={'padding': '20px', 'backgroundColor': '#f8f9fa', 'minHeight': '100vh'})

# Callbacks для обновления графиков
@app.callback(
    Output('avg-price-year-chart', 'figure'),
    Input('avg-price-year-chart', 'id')
)
def update_avg_price_chart(_):
    df = get_avg_price_by_year()
    fig = px.line(df, x='year', y='avg_price',
                  title='Средняя цена жилья по годам',
                  labels={'year': 'Год', 'avg_price': 'Средняя цена (£)'},
                  markers=True,
                  line_shape='spline')
    fig.update_traces(line=dict(width=3, color='#3498db'))
    fig.update_layout(hovermode='x unified', xaxis_title='Год', yaxis_title='Цена (£)')
    return fig

@app.callback(
    Output('london-districts-chart', 'figure'),
    Input('london-districts-chart', 'id')
)
def update_london_districts_chart(_):
    df = get_expensive_london_districts()
    fig = px.bar(df, x='avg_price', y='district',
                 title='Топ-20 дорогих районов Лондона (по возрастанию)',
                 labels={'avg_price': 'Средняя цена (£)', 'district': 'Район'},
                 orientation='h',
                 color='avg_price',
                 color_continuous_scale='Viridis')
    fig.update_layout(showlegend=False, height=600)
    return fig

@app.callback(
    Output('districts-city-chart', 'figure'),
    Input('districts-city-chart', 'id')
)
def update_districts_city_chart(_):
    df = get_districts_per_city()
    fig = px.bar(df, x='town', y='district_count',
                 title='Количество районов в городах',
                 labels={'town': 'Город', 'district_count': 'Количество районов'},
                 color='district_count',
                 color_continuous_scale='Blues')
    fig.update_layout(xaxis_tickangle=-45, height=500, showlegend=False)
    return fig

@app.callback(
    Output('price-diff-chart', 'figure'),
    Input('price-diff-chart', 'id')
)
def update_price_diff_chart(_):
    df = get_price_diff_from_avg()

    # Создаем цветовую шкалу: зеленый для положительных, красный для отрицательных
    df['color'] = df['price_diff'].apply(lambda x: 'positive' if x > 0 else 'negative')

    fig = px.bar(df, x='district', y='price_diff',
                 title='Разница цен районов от средней (последний год)',
                 labels={'district': 'Район', 'price_diff': 'Разница от средней (£)'},
                 color='price_diff',
                 color_continuous_scale='RdBu')
    fig.add_hline(y=0, line_dash="dash", line_color="black", line_width=2)
    fig.update_layout(xaxis_tickangle=-45, height=600,
                      hovermode='x unified',
                      xaxis_title='Район',
                      yaxis_title='Разница от средней цены (£)')
    return fig

@app.callback(
    [Output('city-dropdown', 'options'),
     Output('city-dropdown', 'value')],
    Input('dynamic-analysis-chart', 'id')
)
def update_city_dropdown(_):
    df = get_cities_map_data()
    cities = sorted(df['town'].unique().tolist())
    return [{'label': city, 'value': city} for city in cities], cities[0] if cities else None

@app.callback(
    Output('dynamic-analysis-chart', 'figure'),
    [Input('city-dropdown', 'value'),
     Input('property-type-dropdown', 'value')]
)
def update_dynamic_analysis(selected_city, property_type):
    if not selected_city:
        return go.Figure()

    # Формируем запрос в зависимости от выбранного типа жилья
    if property_type == 'all':
        query = f"""
            SELECT
                toYear(date) as year,
                toMonth(date) as month,
                ROUND(AVG(price), 2) as avg_price,
                COUNT() as count
            FROM uk_price_paid
            WHERE town = '{selected_city}'
            GROUP BY year, month
            ORDER BY year, month
            LIMIT 50
        """
    else:
        query = f"""
            SELECT
                toYear(date) as year,
                toMonth(date) as month,
                ROUND(AVG(price), 2) as avg_price,
                COUNT() as count
            FROM uk_price_paid
            WHERE town = '{selected_city}' AND type = '{property_type}'
            GROUP BY year, month
            ORDER BY year, month
            LIMIT 50
        """

    client = get_client()
    df = query_to_df(client, query)

    if df.empty:
        return go.Figure().add_annotation(text="Нет данных для выбранных параметров",
                                         xref="paper", yref="paper",
                                         x=0.5, y=0.5, showarrow=False)

    df['period'] = df['year'].astype(str) + '-' + df['month'].astype(str).str.zfill(2)

    fig = px.line(df, x='period', y='avg_price',
                  title=f'Динамика цен в {selected_city}' +
                        (f' ({property_type})' if property_type != 'all' else ''),
                  labels={'period': 'Период', 'avg_price': 'Средняя цена (£)'},
                  markers=True)
    fig.update_traces(line=dict(width=2, color='#e74c3c'))
    fig.update_layout(xaxis_tickangle=-45, hovermode='x unified',
                      xaxis_title='Период (год-месяц)',
                      yaxis_title='Средняя цена (£)')
    return fig

# Запуск приложения
if __name__ == '__main__':
    print("Запуск дашборда...")
    print("Откройте http://127.0.0.1:8050 в браузере")
    app.run(debug=True, port=8050)
