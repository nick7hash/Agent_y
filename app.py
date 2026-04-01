import dash
from dash import html, dcc, Input, Output, State, ALL
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import requests
import json
import re

# Helper to format numbers
def format_number(num):
    if num >= 1000000:
        return f"{num/1000000:.1f}M"
    elif num >= 1000:
        return f"{num/1000:.1f}K"
    return str(num)

# Load data
try:
    df = pd.read_csv("indian_roads_dataset.csv")
except Exception as e:
    df = pd.DataFrame()

# Prepare Context
def get_data_context(df_sample):
    if df_sample.empty:
        return "Dataset is empty."
    context = f"Dataset Columns: {', '.join(df_sample.columns)}\n"
    context += f"Total Records: {len(df_sample)}\n"
    if 'casualties' in df_sample:
        context += f"Casualties Sum: {df_sample['casualties'].sum()}\n"
    
    if 'accident_severity' in df_sample:
        sev = df_sample['accident_severity'].value_counts().to_dict()
        context += f"Accident Severity Breakdown: {sev}\n"
    if 'cause' in df_sample:
        causes = df_sample['cause'].value_counts().head(5).to_dict()
        context += f"Top 5 Causes: {causes}\n"
    if 'state' in df_sample:
        states = df_sample['state'].value_counts().head(5).to_dict()
        context += f"Top 5 States with most accidents: {states}\n"
    if 'risk_score' in df_sample:
        avg_risk = df_sample['risk_score'].mean()
        context += f"Average Risk Score: {avg_risk:.2f}\n"
        
    return context

data_context = get_data_context(df)

# Initialize Dash App
app = dash.Dash(__name__, external_stylesheets=[
    dbc.themes.CERULEAN,
    "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap",
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"
], suppress_callback_exceptions=True)
app.title = "Indian Roads Dashboard"

# Custom CSS
custom_style = """
html, body {
    font-family: 'Inter', sans-serif;
    background: #f0f9ff;
    color: #0f172a;
    margin: 0;
    padding: 0;
}
.sidebar {
    background-color: #ffffff;
    border-right: 1px solid #bae6fd;
    padding: 20px;
    height: 100vh;
    position: fixed;
    top: 0;
    left: 0;
    width: 380px;
    display: flex;
    flex-direction: column;
}
.main-content {
    margin-left: 380px;
    padding: 30px;
    background: #f0f9ff;
    min-height: 100vh;
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #e0f2fe;
    border-radius: 12px;
    padding: 20px;
    text-align: center;
    box-shadow: 0 4px 6px -1px rgba(14, 165, 233, 0.1), 0 2px 4px -1px rgba(14, 165, 233, 0.06);
    transition: transform 0.2s, box-shadow 0.2s;
}
.kpi-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 10px 15px -3px rgba(14, 165, 233, 0.2);
}
.kpi-value {
    font-size: 2.2rem;
    font-weight: 700;
    color: #0284c7;
    margin: 10px 0;
}
.kpi-label {
    font-size: 0.9rem;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-weight: 600;
}
.chat-container {
    flex-grow: 1;
    overflow-y: auto;
    margin-bottom: 20px;
    padding-right: 10px;
}
.chat-container::-webkit-scrollbar {
    width: 6px;
}
.chat-container::-webkit-scrollbar-track {
    background: #f1f5f9; 
    border-radius: 4px;
}
.chat-container::-webkit-scrollbar-thumb {
    background: #cbd5e1; 
    border-radius: 4px;
}
.chat-container::-webkit-scrollbar-thumb:hover {
    background: #94a3b8; 
}
.chat-msg-wrapper {
    display: flex;
    flex-direction: column;
    margin-bottom: 15px;
}
.chat-msg-user {
    background-color: #e0f2fe;
    color: #0c4a6e;
    border-radius: 16px 16px 0 16px;
    padding: 12px 16px;
    align-self: flex-end;
    max-width: 85%;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
    font-size: 0.95rem;
}
.chat-msg-bot {
    background-color: #f8fafc;
    color: #334155;
    border: 1px solid #e2e8f0;
    border-radius: 16px 16px 16px 0;
    padding: 12px 16px;
    align-self: flex-start;
    max-width: 95%;
    box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    font-size: 0.95rem;
}
.chart-container {
    background: #ffffff;
    border: 1px solid #e0f2fe;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 20px;
    box-shadow: 0 4px 6px -1px rgba(14, 165, 233, 0.05);
}
"""

# Visualizations Generation
def build_charts():
    if df.empty:
        return {}, {}, {}, {}
        
    map_df = df[['latitude', 'longitude', 'accident_severity', 'risk_score']].dropna()
    if len(map_df) > 5000:
        map_df = map_df.sample(5000)
    
    fig_map = px.scatter_mapbox(map_df, lat="latitude", lon="longitude", color="accident_severity", size="risk_score",
                               color_discrete_map={'fatal':'#ef4444', 'major':'#f59e0b', 'minor':'#0ea5e9'},
                               zoom=3.5, mapbox_style="carto-positron", height=500)
    fig_map.update_layout(margin={"r":0,"t":0,"l":0,"b":0}, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend_title_text='Severity')
    
    sev_counts = df['accident_severity'].value_counts()
    fig_donut = px.pie(values=sev_counts.values, names=sev_counts.index, hole=0.6,
                      color_discrete_sequence=['#0ea5e9', '#f59e0b', '#ef4444'], height=500)
    fig_donut.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin={"r":0,"t":20,"l":0,"b":40},
                            legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5))
                            
    cause_df = df.groupby('cause').size().reset_index(name='count').sort_values(by='count', ascending=True)
    fig_bar = px.bar(cause_df, x='count', y='cause', orientation='h', color_discrete_sequence=['#38bdf8'], height=400)
    fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin={"r":20,"t":20,"l":0,"b":0},
                          xaxis_title="Count", yaxis_title="Cause")
                          
    time_df = df.groupby('hour').size().reset_index(name='count')
    fig_line = px.line(time_df, x='hour', y='count', markers=True, height=400)
    fig_line.update_traces(line_color='#0284c7', line_width=3, marker=dict(size=8, symbol='circle', color='#0369a1'))
    fig_line.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin={"r":20,"t":20,"l":0,"b":0},
                          xaxis_title="Hour of Day", yaxis_title="Number of Accidents")
                          
    return fig_map, fig_donut, fig_bar, fig_line

if not df.empty:
    fig_map, fig_donut, fig_bar, fig_line = build_charts()
    
    total_accidents = len(df)
    total_fatal = len(df[df['accident_severity'] == 'fatal']) if 'accident_severity' in df else 0
    avg_risk = df['risk_score'].mean() if 'risk_score' in df else 0
    total_casualties = df['casualties'].sum() if 'casualties' in df else 0
    
    kpis = dbc.Row([
        dbc.Col(html.Div([html.Div("Total Accidents", className="kpi-label"), html.Div(format_number(total_accidents), className="kpi-value")], className="kpi-card"), width=3),
        dbc.Col(html.Div([html.Div("Fatal Incidents", className="kpi-label"), html.Div(format_number(total_fatal), className="kpi-value")], className="kpi-card"), width=3),
        dbc.Col(html.Div([html.Div("Avg Risk Score", className="kpi-label"), html.Div(f"{avg_risk:.2f}", className="kpi-value")], className="kpi-card"), width=3),
        dbc.Col(html.Div([html.Div("Total Casualties", className="kpi-label"), html.Div(format_number(total_casualties), className="kpi-value")], className="kpi-card"), width=3),
    ], className="mb-4")
else:
    kpis = html.Div("Data not loaded.", className="alert alert-danger")
    fig_map, fig_donut, fig_bar, fig_line = {}, {}, {}, {}

sidebar = html.Div([
    html.H3("💬 Dataset Assistant", className="mb-2", style={"fontWeight": "700", "fontSize": "1.5rem"}),
    html.P("Ask insights about the Indian Roads dataset using Ollama (qwen3:4b).", className="text-muted small mb-4"),
    
    html.Div(id="chat-history-container", className="chat-container"),
    
    html.Div([
        dcc.Loading(
            id="loading-chat",
            type="dot",
            color="#0284c7",
            children=html.Div(id="chat-loading-output")
        ),
        dbc.InputGroup([
            dbc.Input(id="chat-input", placeholder="Ask about the data...", type="text", autocomplete="off"),
            dbc.Button(html.I(className="fas fa-paper-plane"), id="chat-submit", color="primary")
        ], className="mt-2")
    ])
], className="sidebar")

main_content = html.Div([
    html.H1("🛣️ Indian Roads Safety Dashboard", className="mb-4", style={"fontWeight": "700"}),
    kpis,
    dbc.Row([
        dbc.Col(html.Div([
            html.H4("Accident Density Map", className="mb-3", style={"fontWeight": "600"}),
            dcc.Graph(figure=fig_map, config={'displayModeBar': False})
        ], className="chart-container"), width=8),
        dbc.Col(html.Div([
            html.H4("Severity Breakdown", className="mb-3", style={"fontWeight": "600"}),
            dcc.Graph(figure=fig_donut, config={'displayModeBar': False})
        ], className="chart-container"), width=4),
    ], className="mb-4"),
    dbc.Row([
        dbc.Col(html.Div([
            html.H4("Primary Causes of Accidents", className="mb-3", style={"fontWeight": "600"}),
            dcc.Graph(figure=fig_bar, config={'displayModeBar': False})
        ], className="chart-container"), width=6),
        dbc.Col(html.Div([
            html.H4("Accidents by Time of Day", className="mb-3", style={"fontWeight": "600"}),
            dcc.Graph(figure=fig_line, config={'displayModeBar': False})
        ], className="chart-container"), width=6),
    ])
], className="main-content")

app.layout = html.Div([
    html.Style(custom_style),
    dcc.Store(id='chat-store', data=[]),
    sidebar,
    main_content
])

@app.callback(
    Output('chat-store', 'data'),
    Output('chat-input', 'value'),
    Output('chat-loading-output', 'children'),
    Input('chat-submit', 'n_clicks'),
    Input('chat-input', 'n_submit'),
    State('chat-input', 'value'),
    State('chat-store', 'data'),
    prevent_initial_call=True
)
def handle_chat(n_clicks, n_submit, user_text, chat_history):
    ctx = dash.callback_context
    if not ctx.triggered or not user_text:
        return dash.no_update, dash.no_update, ""
        
    chat_history.append({'role': 'user', 'text': user_text})
    
    system_prompt = (
        "You are a concise data analyst assistant. Answer questions ONLY using the "
        "dataset context below. Keep answers short and factual. "
        "Do NOT include reasoning or thinking steps in your response — give the final answer only.\\n\\n"
        f"Context:\\n{data_context}"
    )

    payload = {
        "model": "qwen3:4b",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text + " /no_think"}
        ],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 300}
    }

    try:
        response = requests.post("http://localhost:11434/api/chat", json=payload, timeout=90)
        response.raise_for_status()
        data = response.json()
        bot_reply = data.get("message", {}).get("content", "")
        bot_reply = re.sub(r"<think>.*?</think>", "", bot_reply, flags=re.DOTALL).strip()
    except requests.exceptions.ConnectionError:
        bot_reply = "❌ **Cannot connect to Ollama.** Make sure Ollama is running and `qwen3:4b` is available."
    except Exception as e:
        bot_reply = f"❌ **Error:** `{str(e)}`"
        
    chat_history.append({'role': 'bot', 'text': bot_reply})
    return chat_history, "", ""

@app.callback(
    Output('chat-history-container', 'children'),
    Input('chat-store', 'data')
)
def update_chat_display(chat_history):
    messages = []
    
    if not chat_history:
        messages.append(
            html.Div([
                html.Div(dcc.Markdown("Hi! I'm your data assistant. How can I help you analyze the Indian Roads dataset?"), className="chat-msg-bot")
            ], className="chat-msg-wrapper")
        )
        
    for msg in chat_history:
        wrapper_class = "chat-msg-wrapper align-items-end" if msg['role'] == 'user' else "chat-msg-wrapper align-items-start"
        msg_class = "chat-msg-user" if msg['role'] == 'user' else "chat-msg-bot"
        messages.append(
            html.Div([
                html.Div(dcc.Markdown(msg['text'], style={"margin": 0}), className=msg_class)
            ], className=wrapper_class)
        )
        
    messages.append(html.Div(id='scroll-bottom', style={'paddingTop': '10px'}))
    return messages

app.clientside_callback(
    """
    function(children) {
        var container = document.getElementById('chat-history-container');
        if (container) {
            setTimeout(function() {
                container.scrollTop = container.scrollHeight;
            }, 100);
        }
        return window.dash_clientside.no_update;
    }
    """,
    Output('chat-history-container', 'id'),
    Input('chat-history-container', 'children'),
    prevent_initial_call=True
)

if __name__ == '__main__':
    app.run_server(debug=True, port=8050)
