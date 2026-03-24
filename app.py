import marimo as mo

app = mo.App(width="full")

@app.cell
def __():
    import marimo as mo
    import xarray as xr
    import numpy as np
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import cartopy.crs as ccrs
    import io
    from pathlib import Path
    import os
    
    # Import your custom plotting logic
    try:
        from era5_plot import plot_png
    except ImportError:
        def plot_png(*args, **kwargs):
            return None

    return ccrs, np, pd, plt, xr, mo, Path, os, io, plot_png, matplotlib

@app.cell
def __(Path, os):
    # --- Configuration ---
    # Double-check this path exists on your Mac!
    DATA_DIR = Path("/Users/vapor/Data/model_predict")
    
    if not DATA_DIR.exists():
        status_msg = mo.md(f"❌ **Directory Not Found:** `{DATA_DIR}`")
    else:
        status_msg = mo.md(f"✅ **Connected to:** `{DATA_DIR}`")
        
    return DATA_DIR, status_msg

@app.cell
def __(DATA_DIR, Path, xr, mo):
    # --- Lazy Metadata Loader ---
    def get_available_datasets():
        if not DATA_DIR.exists():
            return {}
        
        datasets = {}
        # Only look at the first 5 directories to prevent hanging on startup
        for d in sorted(list(DATA_DIR.iterdir()))[:10]:
            if d.is_dir():
                nc_files = list(d.glob("*.nc"))
                if nc_files:
                    datasets[d.name] = {"path": str(d)}
        return datasets

    DATASET_INFO = get_available_datasets()
    return DATASET_INFO,

@app.cell
def __(mo):
    # Core state
    get_plots, set_plots = mo.state([])
    return get_plots, set_plots

@app.cell
def __(mo, plot_png, DATA_DIR):
    # --- Simplified Plotter ---
    def generate_spatial_plot(dataset, var_name, t, lev):
        try:
            buf = plot_png(dataset=dataset, t=t, lev=lev, var_name=var_name)
            if buf is None:
                return mo.md("⚠️ Plotter returned no data.")
            buf.seek(0)
            return mo.image(src=buf)
        except Exception as e:
            return mo.md(f"❌ **Plot Error:** {str(e)}")

    return generate_spatial_plot,

@app.cell
def __(DATASET_INFO, mo, set_plots):
    # --- Sidebar ---
    def add_plot(dataset, p_type):
        import time
        if not p_type: return
        set_plots(lambda current: current + [{"dataset": dataset, "type": p_type, "id": time.time()}])

    rows = []
    for name in DATASET_INFO.keys():
        sel = mo.ui.dropdown(
            options={" + ": None, "Map": "Spatial"}, 
            value=None, 
            on_change=lambda v, n=name: add_plot(n, v)
        )
        rows.append(mo.hstack([mo.md(f"**{name}**"), sel], justify="space-between"))

    sidebar = mo.vstack([
        mo.md("# Datasets"),
        mo.md("---"),
        *rows
    ]).style({"padding": "15px", "background": "#f4f4f4"})
    
    return sidebar,

@app.cell
def __(get_plots, mo):
    # Function scope keeps 'p' and 'pid' private to this cell
    def _create_widgets(plots):
        widgets = {}
        for p in plots:
            pid = p['id']
            t_slider = mo.ui.slider(start=0, stop=100, label="Time Step")
            v_drop = mo.ui.dropdown(options=["t2m", "msl", "tp"], value="t2m", label="Var")
            widgets[pid] = {"var": v_drop, "time": t_slider}
        return widgets

    active_widgets = _create_widgets(get_plots())
    return active_widgets,

@app.cell
def __(get_plots, active_widgets, generate_spatial_plot, set_plots, mo):
    # This cell READS .value and ASSEMBLES the UI
    def remove_p(pid):
        set_plots(lambda current: [p for p in current if p['id'] != pid])

    cards = []
    for p in get_plots():
        pid = p['id']
        ds = p['dataset']
        
        # Guard: Ensure widgets exist for this plot
        if pid not in active_widgets:
            continue
            
        w = active_widgets[pid]
        
        # NOW it is safe to access .value because this cell didn't create 'w'
        current_var = w["var"].value
        current_time = w["time"].value
        
        plot_output = generate_spatial_plot(ds, current_var, current_time, 0)
        
        close_btn = mo.ui.button(label="✖", on_click=lambda _id=pid: remove_p(_id), kind="warn")

        card = mo.vstack([
            mo.hstack([mo.md(f"### {ds}"), close_btn], justify="space-between"),
            mo.hstack([w["var"], w["time"]]),
            mo.center(plot_output)
        ]).style({
            "border": "1px solid #ccc", "padding": "15px", "margin": "10px", 
            "border-radius": "10px", "background": "white"
        })
        cards.append(card)

    workspace = mo.vstack(cards) if cards else mo.center(mo.md("### Add a plot to begin"))
    return workspace, cards

@app.cell
def __(sidebar, workspace, status_msg, mo):
    # Final assembly
    layout = mo.hstack([
        sidebar.style({"width": "300px", "border-right": "1px solid #ddd"}),
        mo.vstack([status_msg, workspace]).style({"flex-grow": "1", "padding": "20px"})
    ], align="start")
    
    layout
    return layout,
