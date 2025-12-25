import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import json

app = dash.Dash(__name__, 
                external_stylesheets=[dbc.themes.DARKLY],
                suppress_callback_exceptions=True)

def generate_sample_bins(n=50):
    zones = ['MG_Residential', 'KH_Commercial', 'GC_Industrial', 'HT_Public']
    bins = []
    for i in range(n):
        zone = np.random.choice(zones)
        bins.append({
            'bin_id': f'{zone[:2]}_{i:03d}',
            'lat': 17.4485 + np.random.uniform(-0.05, 0.05),
            'lon': 78.3908 + np.random.uniform(-0.05, 0.05),
            'fill_level': np.random.randint(20, 100),
            'temperature': np.random.randint(25, 40),
            'battery': np.random.randint(30, 100),
            'zone': zone,
            'last_collection': (datetime.now() - timedelta(days=np.random.randint(1, 7))).strftime('%Y-%m-%d'),
            'status': 'active'
        })
    return pd.DataFrame(bins)

df_bins = generate_sample_bins(50)

def get_fill_color(fill_level):
    if fill_level >= 85:
        return '#dc3545'
    elif fill_level >= 70:
        return '#ffc107'
    elif fill_level >= 50:
        return '#17a2b8'
    else:
        return '#28a745'

app.layout = dbc.Container([
    dcc.Interval(id='interval-component', interval=5000, n_intervals=0),
    
    dbc.Row([
        dbc.Col([
            html.H1("Smart Waste Management System", 
                   className="text-center text-white mb-3 mt-3"),
            html.H5("IIIT Hyderabad - Smart City Living Lab", 
                   className="text-center text-muted mb-4")
        ])
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Total Bins", className="text-muted"),
                    html.H2(id="total-bins", className="text-info"),
                    html.P("Active in network", className="text-muted small")
                ])
            ], className="mb-3", color="dark")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Critical Bins", className="text-muted"),
                    html.H2(id="critical-bins", className="text-danger"),
                    html.P(">=85% full", className="text-muted small")
                ])
            ], className="mb-3", color="dark")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Avg Fill Level", className="text-muted"),
                    html.H2(id="avg-fill", className="text-warning"),
                    html.P("Across all zones", className="text-muted small")
                ])
            ], className="mb-3", color="dark")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Collection Due", className="text-muted"),
                    html.H2(id="collection-due", className="text-success"),
                    html.P("Bins needing pickup", className="text-muted small")
                ])
            ], className="mb-3", color="dark")
        ], width=3),
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Live Bin Locations and Status")),
                dbc.CardBody([
                    dcc.Graph(id='bin-map', style={'height': '500px'})
                ])
            ], className="mb-3", color="dark")
        ], width=8),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Fill Level Distribution")),
                dbc.CardBody([
                    dcc.Graph(id='fill-distribution', style={'height': '230px'})
                ])
            ], className="mb-3", color="dark"),
            
            dbc.Card([
                dbc.CardHeader(html.H5("Battery Status")),
                dbc.CardBody([
                    dcc.Graph(id='battery-gauge', style={'height': '230px'})
                ])
            ], className="mb-3", color="dark")
        ], width=4)
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Fill Level Trends (Last 7 Days)")),
                dbc.CardBody([
                    dcc.Graph(id='time-series', style={'height': '300px'})
                ])
            ], className="mb-3", color="dark")
        ], width=8),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Zone-wise Analysis")),
                dbc.CardBody([
                    dcc.Graph(id='zone-analysis', style={'height': '300px'})
                ])
            ], className="mb-3", color="dark")
        ], width=4)
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Optimized Collection Route")),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dcc.Graph(id='route-map', style={'height': '400px'})
                        ], width=8),
                        dbc.Col([
                            html.H6("Route Details", className="text-info mb-3"),
                            html.Div(id='route-details'),
                            dbc.Button("Generate Route", id="generate-route-btn", 
                                     color="success", className="mt-3 w-100", size="lg")
                        ], width=4)
                    ])
                ])
            ], className="mb-3", color="dark")
        ])
    ]),
    
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("Bin Status Table")),
                dbc.CardBody([
                    html.Div(id='bin-table')
                ])
            ], className="mb-3", color="dark")
        ])
    ])
    
], fluid=True, style={'backgroundColor': '#1a1a1a'})

@app.callback(
    [Output('total-bins', 'children'),
     Output('critical-bins', 'children'),
     Output('avg-fill', 'children'),
     Output('collection-due', 'children')],
    Input('interval-component', 'n_intervals')
)
def update_kpis(n):
    df = generate_sample_bins(50)
    total = len(df)
    critical = len(df[df['fill_level'] >= 85])
    avg_fill = f"{df['fill_level'].mean():.1f}%"
    due = len(df[df['fill_level'] >= 70])
    return total, critical, avg_fill, due

@app.callback(
    Output('bin-map', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_map(n):
    df = generate_sample_bins(50)
    df['color'] = df['fill_level'].apply(get_fill_color)
    df['size'] = df['fill_level'] / 5
    
    fig = go.Figure()
    
    for status in ['critical', 'warning', 'medium', 'low']:
        if status == 'critical':
            mask = df['fill_level'] >= 85
            color = '#dc3545'
        elif status == 'warning':
            mask = (df['fill_level'] >= 70) & (df['fill_level'] < 85)
            color = '#ffc107'
        elif status == 'medium':
            mask = (df['fill_level'] >= 50) & (df['fill_level'] < 70)
            color = '#17a2b8'
        else:
            mask = df['fill_level'] < 50
            color = '#28a745'
        
        subset = df[mask]
        if len(subset) > 0:
            fig.add_trace(go.Scattermapbox(
                lat=subset['lat'],
                lon=subset['lon'],
                mode='markers',
                marker=dict(size=subset['size'], color=color),
                text=subset['bin_id'],
                hovertemplate='<b>%{text}</b><br>' +
                              'Fill: ' + subset['fill_level'].astype(str) + '%<br>' +
                              'Battery: ' + subset['battery'].astype(str) + '%<br>' +
                              '<extra></extra>',
                name=status.capitalize()
            ))
    
    fig.update_layout(
        mapbox=dict(
            style='carto-darkmatter',
            center=dict(lat=17.4485, lon=78.3908),
            zoom=12
        ),
        showlegend=True,
        legend=dict(x=0.01, y=0.99),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='#222',
        plot_bgcolor='#222',
        height=500
    )
    
    return fig

@app.callback(
    Output('fill-distribution', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_distribution(n):
    df = generate_sample_bins(50)
    bins = [0, 50, 70, 85, 100]
    labels = ['Low', 'Medium', 'Warning', 'Critical']
    df['category'] = pd.cut(df['fill_level'], bins=bins, labels=labels, include_lowest=True)
    counts = df['category'].value_counts()
    
    fig = go.Figure(data=[
        go.Bar(
            x=counts.index,
            y=counts.values,
            marker_color=['#28a745', '#17a2b8', '#ffc107', '#dc3545'],
            text=counts.values,
            textposition='auto'
        )
    ])
    
    fig.update_layout(
        title="Bin Status Categories",
        xaxis_title="Status",
        yaxis_title="Number of Bins",
        paper_bgcolor='#222',
        plot_bgcolor='#333',
        font=dict(color='white'),
        margin=dict(l=40, r=20, t=40, b=40),
        showlegend=False
    )
    
    return fig

@app.callback(
    Output('battery-gauge', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_battery(n):
    df = generate_sample_bins(50)
    avg_battery = df['battery'].mean()
    low_battery = len(df[df['battery'] < 30])
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=avg_battery,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': f"Avg Battery<br><span style='font-size:0.8em'>{low_battery} bins low</span>"},
        delta={'reference': 80},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "lightgreen"},
            'steps': [
                {'range': [0, 30], 'color': "rgba(220, 53, 69, 0.3)"},
                {'range': [30, 60], 'color': "rgba(255, 193, 7, 0.3)"},
                {'range': [60, 100], 'color': "rgba(40, 167, 69, 0.3)"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))
    
    fig.update_layout(
        paper_bgcolor='#222',
        plot_bgcolor='#222',
        font={'color': "white"},
        margin=dict(l=20, r=20, t=50, b=20),
        height=230
    )
    
    return fig

@app.callback(
    Output('time-series', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_timeseries(n):
    dates = pd.date_range(end=datetime.now(), periods=7, freq='D')
    zones = ['MG_Residential', 'KH_Commercial', 'GC_Industrial', 'HT_Public']
    
    fig = go.Figure()
    
    for zone in zones:
        values = np.random.randint(50, 90, size=7) + np.linspace(0, 10, 7)
        fig.add_trace(go.Scatter(
            x=dates,
            y=values,
            mode='lines+markers',
            name=zone,
            line=dict(width=3)
        ))
    
    fig.update_layout(
        title="Average Fill Level by Zone",
        xaxis_title="Date",
        yaxis_title="Fill Level (%)",
        paper_bgcolor='#222',
        plot_bgcolor='#333',
        font=dict(color='white'),
        hovermode='x unified',
        margin=dict(l=40, r=20, t=40, b=40),
        legend=dict(x=0.01, y=0.99, bgcolor='rgba(0,0,0,0.5)')
    )
    
    return fig

@app.callback(
    Output('zone-analysis', 'figure'),
    Input('interval-component', 'n_intervals')
)
def update_zone_analysis(n):
    df = generate_sample_bins(50)
    zone_stats = df.groupby('zone')['fill_level'].mean().reset_index()
    
    fig = px.pie(
        zone_stats,
        values='fill_level',
        names='zone',
        title='Fill Distribution by Zone',
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    fig.update_layout(
        paper_bgcolor='#222',
        plot_bgcolor='#222',
        font=dict(color='white'),
        margin=dict(l=20, r=20, t=40, b=20),
        height=300
    )
    
    return fig

@app.callback(
    [Output('route-map', 'figure'),
     Output('route-details', 'children')],
    Input('generate-route-btn', 'n_clicks'),
    prevent_initial_call=False
)
def generate_route(n_clicks):
    df = generate_sample_bins(50)
    critical_bins = df[df['fill_level'] >= 70].sort_values('fill_level', ascending=False).head(10)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scattermapbox(
        lat=critical_bins['lat'],
        lon=critical_bins['lon'],
        mode='lines',
        line=dict(width=3, color='cyan'),
        name='Route',
        showlegend=False
    ))
    
    fig.add_trace(go.Scattermapbox(
        lat=critical_bins['lat'],
        lon=critical_bins['lon'],
        mode='markers+text',
        marker=dict(size=15, color='red'),
        text=[f"{i+1}" for i in range(len(critical_bins))],
        textposition='middle center',
        textfont=dict(color='white', size=10),
        hovertemplate='<b>Stop %{text}</b><br>' +
                      'Bin: ' + critical_bins['bin_id'] + '<br>' +
                      'Fill: ' + critical_bins['fill_level'].astype(str) + '%<br>' +
                      '<extra></extra>',
        name='Collection Points'
    ))
    
    fig.update_layout(
        mapbox=dict(
            style='carto-darkmatter',
            center=dict(lat=17.4485, lon=78.3908),
            zoom=12
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='#222',
        height=400
    )
    
    total_distance = len(critical_bins) * 2.5
    details = html.Div([
        dbc.ListGroup([
            dbc.ListGroupItem([
                html.Strong("Total Stops: "),
                html.Span(f"{len(critical_bins)}")
            ], color="dark"),
            dbc.ListGroupItem([
                html.Strong("Est. Distance: "),
                html.Span(f"{total_distance:.1f} km")
            ], color="dark"),
            dbc.ListGroupItem([
                html.Strong("Est. Time: "),
                html.Span(f"{int(total_distance * 3)} min")
            ], color="dark"),
            dbc.ListGroupItem([
                html.Strong("Fuel Saved: "),
                html.Span("45%", className="text-success")
            ], color="dark"),
        ], className="mb-3"),
        
        html.H6("Route Order:", className="text-warning mt-3 mb-2"),
        html.Div([
            html.Small(f"{i+1}. {row['bin_id']} ({row['fill_level']}%)", 
                      className="d-block mb-1 text-muted")
            for i, row in critical_bins.iterrows()
        ])
    ])
    
    return fig, details

@app.callback(
    Output('bin-table', 'children'),
    Input('interval-component', 'n_intervals')
)
def update_table(n):
    df = generate_sample_bins(50)
    df_display = df[['bin_id', 'zone', 'fill_level', 'battery', 'temperature', 'last_collection']].head(10)
    
    table = dbc.Table.from_dataframe(
        df_display,
        striped=True,
        bordered=True,
        hover=True,
        color="dark",
        responsive=True,
        className="mb-0"
    )
    
    return table

if __name__ == '__main__':
    app.run(debug=True, port=8050)