"""
F1 Telemetry Dashboard — Dash (Python)
Interface web temps réel : pneus, moteur, deltas de temps.

Lancer : python app.py
Ouvrir : http://127.0.0.1:8050

Conformité RGPD :
  - Pas de cookies de tracking
  - Pas de connexion externe
  - Bouton "Effacer les données" (droit à l'effacement)
  - Aucune donnée personnelle traitée
"""

import dash
from dash import dcc, html, Input, Output, callback, no_update
import plotly.graph_objs as go
import plotly.express as px
from data_store import store
from telemetry_parser import ms_to_str
import zmq_listener

# ── Démarrer le listener ZMQ ─────────────────────────────────
zmq_listener.start()

# ── Constantes visuelles ─────────────────────────────────────
DARK_BG    = "#0d0d0d"
CARD_BG    = "#161616"
BORDER     = "#2a2a2a"
RED_F1     = "#e8002d"
WHITE      = "#f0f0f0"
GREY       = "#888888"

TYRE_COLORS = {"FL": "#00d2ff", "FR": "#ff6b35", "RL": "#7ed321", "RR": "#f5a623"}
COMPOUND_NAMES = {16:"C5",17:"C4",18:"C3",19:"C2",20:"C1",7:"Inter",8:"Wet"}
ERS_MODES = {0:"None",1:"Low",2:"Medium",3:"High",4:"Overtake",5:"Hotlap"}

def _card(children, style=None):
    base = {
        "background": CARD_BG, "border": f"1px solid {BORDER}",
        "borderRadius": "8px", "padding": "16px",
    }
    if style:
        base.update(style)
    return html.Div(children, style=base)

def _label(text):
    return html.Div(text, style={"color": GREY, "fontSize": "11px",
                                  "letterSpacing": "2px", "textTransform": "uppercase",
                                  "marginBottom": "4px"})

def _value(text, color=WHITE, size="28px"):
    return html.Div(text, style={"color": color, "fontSize": size,
                                  "fontWeight": "bold", "fontFamily": "monospace"})

# ── Jauge pneu ───────────────────────────────────────────────
def _tyre_gauge(label, pressure, inner_temp, color):
    temp_color = WHITE
    if inner_temp > 110: temp_color = "#ff3333"
    elif inner_temp > 100: temp_color = "#ff9900"
    elif inner_temp > 80:  temp_color = "#00cc44"
    return html.Div([
        html.Div(label, style={"color": color, "fontWeight": "bold",
                                "fontSize": "12px", "textAlign": "center"}),
        html.Div(f"{pressure:.1f}", style={"color": WHITE, "fontSize": "22px",
                                            "fontWeight": "bold", "fontFamily": "monospace",
                                            "textAlign": "center"}),
        html.Div("PSI", style={"color": GREY, "fontSize": "10px", "textAlign": "center"}),
        html.Div(f"{inner_temp}°C", style={"color": temp_color, "fontSize": "14px",
                                            "fontFamily": "monospace", "textAlign": "center",
                                            "marginTop": "4px"}),
    ], style={"background": "#1e1e1e", "border": f"2px solid {color}",
               "borderRadius": "6px", "padding": "10px", "width": "80px"})

# ── Barre throttle/frein ─────────────────────────────────────
def _pedal_bar(label, value, color):
    return html.Div([
        html.Div(label, style={"color": GREY, "fontSize": "10px", "letterSpacing": "2px"}),
        html.Div(style={
            "height": "120px", "width": "24px", "background": "#1e1e1e",
            "borderRadius": "3px", "position": "relative", "overflow": "hidden",
        }, children=[
            html.Div(style={
                "position": "absolute", "bottom": "0", "width": "100%",
                "height": f"{value * 100:.0f}%",
                "background": color, "borderRadius": "3px",
                "transition": "height 0.1s",
            })
        ]),
        html.Div(f"{value*100:.0f}%", style={"color": color, "fontSize": "11px",
                                               "fontFamily": "monospace", "marginTop": "4px"}),
    ], style={"display": "flex", "flexDirection": "column", "alignItems": "center", "gap": "4px"})

# ── Layout ───────────────────────────────────────────────────
app = dash.Dash(
    __name__,
    title="F1 Telemetry Dashboard",
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
    # Pas de meta tracking — conformité RGPD
    suppress_callback_exceptions=True,
)
app.server.config["SESSION_COOKIE_SAMESITE"] = "Strict"

app.layout = html.Div(style={
    "background": DARK_BG, "minHeight": "100vh", "color": WHITE,
    "fontFamily": "'Segoe UI', monospace", "padding": "16px",
}, children=[
    # Header
    html.Div([
        html.Div([
            html.Span("F1", style={"color": RED_F1, "fontWeight": "900", "fontSize": "24px"}),
            html.Span(" TELEMETRY", style={"fontWeight": "300", "fontSize": "20px", "letterSpacing": "6px"}),
        ]),
        html.Div([
            html.Span(id="connection-status", style={"fontSize": "12px"}),
            html.Button("⬛ Effacer les données", id="btn-clear", n_clicks=0,
                        title="Droit à l'effacement RGPD",
                        style={"background": "transparent", "border": f"1px solid {BORDER}",
                               "color": GREY, "padding": "6px 14px", "borderRadius": "4px",
                               "cursor": "pointer", "fontSize": "11px", "marginLeft": "16px"}),
        ], style={"display": "flex", "alignItems": "center"}),
    ], style={"display": "flex", "justifyContent": "space-between",
               "alignItems": "center", "marginBottom": "20px",
               "borderBottom": f"1px solid {BORDER}", "paddingBottom": "12px"}),

    # Ligne 1 : métriques clés
    html.Div(id="metrics-row", style={"display": "grid",
        "gridTemplateColumns": "repeat(6, 1fr)", "gap": "12px", "marginBottom": "16px"}),

    # Ligne 2 : pneus + pédales + ERS
    html.Div([
        # Pneus
        _card([
            _label("Pneus — Pression & Température"),
            html.Div(id="tyres-display", style={
                "display": "grid", "gridTemplateColumns": "1fr 1fr",
                "gap": "8px", "marginTop": "10px",
            }),
        ], {"flex": "1"}),

        # Pédales
        _card([
            _label("Pédales"),
            html.Div(id="pedals-display", style={
                "display": "flex", "gap": "20px", "justifyContent": "center",
                "marginTop": "10px",
            }),
        ], {"width": "140px"}),

        # ERS & Carburant
        _card([
            _label("ERS & Carburant"),
            html.Div(id="ers-display", style={"marginTop": "10px"}),
        ], {"width": "200px"}),

    ], style={"display": "flex", "gap": "12px", "marginBottom": "16px"}),

    # Ligne 3 : graphiques
    html.Div([
        _card([
            _label("Vitesse (km/h)"),
            dcc.Graph(id="speed-graph", config={"displayModeBar": False},
                      style={"height": "160px"}),
        ], {"flex": "1"}),
        _card([
            _label("Températures pneus intérieures (°C)"),
            dcc.Graph(id="tyre-temp-graph", config={"displayModeBar": False},
                      style={"height": "160px"}),
        ], {"flex": "1"}),
        _card([
            _label("Throttle / Frein"),
            dcc.Graph(id="pedal-graph", config={"displayModeBar": False},
                      style={"height": "160px"}),
        ], {"flex": "1"}),
    ], style={"display": "flex", "gap": "12px", "marginBottom": "16px"}),

    # Ligne 4 : temps au tour
    _card([
        _label("Temps au tour"),
        html.Div(id="lap-display"),
    ]),

    # Ticker de mise à jour
    dcc.Interval(id="interval", interval=200, n_intervals=0),

    # Notice RGPD
    html.Div([
        "🔒 Données traitées localement uniquement · Aucune transmission externe · ",
        html.A("Politique de confidentialité", href="/privacy", style={"color": GREY}),
    ], style={"color": "#555", "fontSize": "10px", "textAlign": "center",
               "marginTop": "20px", "letterSpacing": "1px"}),
])

# ── Graphique vide ───────────────────────────────────────────
_empty_fig = go.Figure(layout=go.Layout(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=0, r=0, t=0, b=0),
    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
))

# ── Callbacks ────────────────────────────────────────────────
@callback(
    Output("metrics-row",    "children"),
    Output("tyres-display",  "children"),
    Output("pedals-display", "children"),
    Output("ers-display",    "children"),
    Output("speed-graph",    "figure"),
    Output("tyre-temp-graph","figure"),
    Output("pedal-graph",    "figure"),
    Output("lap-display",    "children"),
    Output("connection-status", "children"),
    Input("interval",        "n_intervals"),
    Input("btn-clear",       "n_clicks"),
)
def update_dashboard(n, n_clear):
    from dash import ctx as dash_ctx
    if dash_ctx.triggered_id == "btn-clear":
        store.clear()

    snap   = store.latest()
    hist   = store.history()
    xs     = list(range(len(hist)))
    status = "🟢 EN DIRECT" if snap else "⚪ En attente du jeu..."

    if not snap:
        return (
            [_card([_label("En attente..."), _value("--")]) for _ in range(6)],
            [], [], [], _empty_fig, _empty_fig, _empty_fig, [], status
        )

    compound = COMPOUND_NAMES.get(snap.tyre_compound, "?")
    ers_mode = ERS_MODES.get(snap.ers_deploy_mode, "?")

    # ── Métriques clés
    metrics = [
        _card([_label("Vitesse"), _value(f"{snap.speed_kmh}", RED_F1, "36px"), _value("km/h", GREY, "12px")]),
        _card([_label("RPM"), _value(f"{snap.rpm:,}"), _value(f"Rapp. {snap.gear}", GREY, "12px")]),
        _card([_label("Moteur"), _value(f"{snap.engine_temp}°", WHITE if snap.engine_temp < 115 else "#ff3333"),
               _value("°C", GREY, "12px")]),
        _card([_label("Position"), _value(f"P{snap.position}")]),
        _card([_label("Tour"), _value(f"{snap.lap_num}"),
               html.Div("⚠ INVALIDE" if snap.lap_invalid else "",
                        style={"color": "#ff9900", "fontSize": "10px"})]),
        _card([_label(f"Pneu · {compound} · {snap.tyres_age_laps}L"),
               _value(f"{snap.tyre_inner_temp[2]}°", WHITE, "22px"),
               _value("FL intérieur", GREY, "11px")]),
    ]

    # ── Pneus (disposition voiture : FL FR / RL RR)
    positions = [("FL", 2), ("FR", 3), ("RL", 0), ("RR", 1)]
    tyres = [
        _tyre_gauge(lbl, snap.tyre_pressure[idx], snap.tyre_inner_temp[idx], TYRE_COLORS[lbl])
        for lbl, idx in positions
    ]

    # ── Pédales
    pedals = [
        _pedal_bar("GAS",  snap.throttle, "#00cc44"),
        _pedal_bar("BRK",  snap.brake,    RED_F1),
    ]

    # ── ERS & Carburant
    ers_pct = snap.ers_pct
    ers_color = "#00d2ff" if ers_pct > 20 else "#ff9900"
    ers_display = html.Div([
        html.Div([
            _label("ERS"),
            html.Div(style={"height": "8px", "background": "#1e1e1e", "borderRadius": "4px",
                             "overflow": "hidden", "marginTop": "4px"},
                     children=[html.Div(style={"width": f"{ers_pct:.0f}%", "height": "100%",
                                                "background": ers_color, "borderRadius": "4px"})]),
            html.Div(f"{ers_pct:.0f}% · {ers_mode}", style={"color": ers_color, "fontSize": "12px",
                                                              "fontFamily": "monospace", "marginTop": "4px"}),
        ], style={"marginBottom": "12px"}),
        html.Div([
            _label("Carburant"),
            _value(f"{snap.fuel_kg:.1f} kg"),
            html.Div(f"~{snap.fuel_laps_left:.1f} tours", style={"color": GREY, "fontSize": "12px"}),
        ]),
        html.Div("DRS ON" if snap.drs else "", style={"color": "#00ff88", "fontWeight": "bold",
                                                        "fontSize": "14px", "marginTop": "8px",
                                                        "letterSpacing": "3px"}),
    ])

    # ── Graphique vitesse
    speed_fig = go.Figure(
        data=[go.Scatter(x=xs, y=store.speed_history(), mode="lines",
                         line=dict(color=RED_F1, width=2), fill="tozeroy",
                         fillcolor="rgba(232,0,45,0.1)")],
        layout=go.Layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=30, r=0, t=0, b=20),
            xaxis=dict(showgrid=False, zeroline=False, color=GREY),
            yaxis=dict(showgrid=True, gridcolor=BORDER, zeroline=False, color=GREY),
        )
    )

    # ── Graphique températures pneus
    tyre_hist = store.tyre_temp_history()
    tyre_fig  = go.Figure(layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=30, r=0, t=0, b=20), legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=WHITE)),
        xaxis=dict(showgrid=False, zeroline=False, color=GREY),
        yaxis=dict(showgrid=True, gridcolor=BORDER, zeroline=False, color=GREY),
    ))
    for pos, color in TYRE_COLORS.items():
        tyre_fig.add_trace(go.Scatter(x=xs, y=tyre_hist[pos], name=pos,
                                       mode="lines", line=dict(color=color, width=1.5)))

    # ── Graphique pédales
    t_hist, b_hist = store.throttle_brake_history()
    pedal_fig = go.Figure(
        data=[
            go.Scatter(x=xs, y=t_hist, name="Gas", mode="lines",
                       line=dict(color="#00cc44", width=1.5), fill="tozeroy",
                       fillcolor="rgba(0,204,68,0.1)"),
            go.Scatter(x=xs, y=b_hist, name="Frein", mode="lines",
                       line=dict(color=RED_F1, width=1.5), fill="tozeroy",
                       fillcolor="rgba(232,0,45,0.1)"),
        ],
        layout=go.Layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=30, r=0, t=0, b=20),
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=WHITE)),
            xaxis=dict(showgrid=False, zeroline=False, color=GREY),
            yaxis=dict(showgrid=True, gridcolor=BORDER, zeroline=False, color=GREY,
                       range=[0, 1]),
        )
    )

    # ── Temps au tour
    s1_color = "#aaa"
    s2_color = "#aaa"
    delta_color = "#00cc44" if snap.delta_leader_ms <= 0 else "#ff3333"
    lap_display = html.Div([
        html.Div([
            html.Div([_label("Meilleur tour"), _value(ms_to_str(snap.last_lap_ms))]),
            html.Div([_label("Tour actuel"),   _value(ms_to_str(snap.current_lap_ms), RED_F1)]),
            html.Div([_label("S1"), _value(ms_to_str(snap.sector1_ms), s1_color, "18px")]),
            html.Div([_label("S2"), _value(ms_to_str(snap.sector2_ms), s2_color, "18px")]),
            html.Div([_label("Delta leader"),
                      _value(f"{'+' if snap.delta_leader_ms > 0 else ''}{snap.delta_leader_ms/1000:.3f}s",
                             delta_color, "20px")]),
        ], style={"display": "flex", "gap": "32px", "alignItems": "flex-end"}),
    ])

    return (metrics, tyres, pedals, ers_display,
            speed_fig, tyre_fig, pedal_fig, lap_display, status)


# ── Page RGPD ────────────────────────────────────────────────
@app.server.route("/privacy")
def privacy():
    return """
    <html><body style="background:#0d0d0d;color:#f0f0f0;font-family:monospace;padding:40px;max-width:700px">
    <h1 style="color:#e8002d">Politique de confidentialité</h1>
    <p>Ce dashboard traite exclusivement des données techniques de télémétrie de course (vitesse, RPM,
    températures, pressions). <strong>Aucune donnée personnelle</strong> n'est collectée, stockée ou transmise.</p>
    <ul>
      <li>Toutes les données restent sur votre machine locale.</li>
      <li>Aucun cookie de tracking n'est utilisé.</li>
      <li>Aucune connexion vers des serveurs externes.</li>
      <li>L'historique est limité à 500 points (environ 17 secondes).</li>
      <li>Le bouton "Effacer les données" supprime immédiatement tout l'historique en mémoire.</li>
    </ul>
    <p>Conformément au RGPD (Règlement UE 2016/679), vous disposez d'un droit d'effacement
    exercé via le bouton dédié dans l'interface.</p>
    </body></html>
    """


if __name__ == "__main__":
    print("F1 Telemetry Dashboard")
    print("Ouvrir : http://127.0.0.1:8050")
    app.run(debug=False, host="127.0.0.1", port=8050)
