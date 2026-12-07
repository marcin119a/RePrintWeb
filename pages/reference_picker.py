"""Bundled reference signature sets and the switch that picks one.

Shared by every page that offers a reference file. ``reference_picker(suffix)``
returns the component and registers its callback; the page keeps reading the
chosen file from ``dropdown-<suffix>`` (a path relative to data/signatures/).
"""
import dash_mantine_components as dmc
import pandas as pd
from dash import Input, Output, dcc, html

from main import app
from utils.utils import FILES, DEFAULT_SIGNATURES


def _reference_label(file):
    """'COSMIC_v3.4_SBS_GRCh38.txt' -> 'COSMIC v3.4 (GRCh38)'."""
    if file.startswith('COSMIC'):
        _, version, _, build = file.rsplit('.', 1)[0].split('_')
        return f'COSMIC {version} ({build})'
    return f'{file.rsplit(".", 1)[0].title()} strand'


# Experimentally derived signatures.
# COSMIC files come from https://cancer.sanger.ac.uk/signatures/downloads/
EXPERIMENTAL_FILES = {
    **{
        f'experimental/COSMIC_Experimental_SBS-96_{species}_{kind}_v1.0.tsv':
            f'COSMIC Experimental v1.0: {species} ({kind.lower()})'
        for species in ('Human', 'Mouse')
        for kind in ('Filtered', 'Unfiltered')
    },
    'Kucab2019-sub_signature.txt': 'Kucab 2019: environmental mutagens (all profiles)',
    'paper/RePrint_Kucab2019_mutagens.txt': 'Kucab 2019: environmental mutagens (RePrint paper subset)',
    'paper/RePrint_Zou2021_repair_KO.txt': 'Zou 2021: DNA repair gene knockouts',
    'Zou2018-signatures.SBS-96.tsv': 'Zou 2018: DNA repair gene knockouts',
}

# COSMIC signatures for the mouse genome builds, newest first. COSMIC publishes
# mm39 only for v3.6.
MOUSE_FILES = ['COSMIC_v3.6_SBS_mm39.txt'] + [
    f'COSMIC_{version}_SBS_{build}.txt'
    for build in ('mm10', 'mm9')
    for version in ('v3.6', 'v3.5', 'v3.4', 'v3.3.1', 'v3.2', 'v3.1', 'v3', 'v2', 'v1')
]

CATEGORIES = [
    {'label': 'Human Cancer Signatures', 'value': 'human'},
    {'label': 'Experimental Signatures', 'value': 'experimental'},
    {'label': 'Mouse Signatures', 'value': 'mouse'},
]
REFERENCE_OPTIONS = {
    'human': [{'label': _reference_label(f), 'value': f} for f in FILES],
    'experimental': [{'label': label, 'value': f} for f, label in EXPERIMENTAL_FILES.items()],
    'mouse': [{'label': _reference_label(f), 'value': f} for f in MOUSE_FILES],
}
REFERENCE_DEFAULTS = {
    'human': DEFAULT_SIGNATURES,
    'experimental': next(iter(EXPERIMENTAL_FILES)),
    'mouse': 'COSMIC_v3.4_SBS_mm10.txt',
}

# Signature names of every bundled file, keyed like the dropdown values.
SIGNATURE_NAMES = {
    file: pd.read_csv(f'data/signatures/{file}', sep='\t', nrows=0).columns[1:].to_list()
    for file in [*FILES, *EXPERIMENTAL_FILES, *MOUSE_FILES]
}

# Styles for the whole picker, for pages that hide it while uploads are active.
PICKER_VISIBLE = {'display': 'block', 'marginTop': '1.5rem'}
PICKER_HIDDEN = {'display': 'none'}


def reference_picker(suffix, size="md", value=DEFAULT_SIGNATURES, placeholder=None):
    """Category switch plus 'Release Version' dropdown.

    Component ids: ``reference-picker-<suffix>`` (wrapper),
    ``signature-category-<suffix>`` (switch), ``dropdown-<suffix>`` (file).
    """
    @app.callback(
        [Output(f'dropdown-{suffix}', 'options'),
         Output(f'dropdown-{suffix}', 'value')],
        Input(f'signature-category-{suffix}', 'value'),
        prevent_initial_call=True,
    )
    def set_category(category):
        return REFERENCE_OPTIONS[category], REFERENCE_DEFAULTS[category]

    return html.Div(
        id=f'reference-picker-{suffix}',
        style=PICKER_VISIBLE,
        children=[
            dmc.SegmentedControl(
                id=f'signature-category-{suffix}',
                data=CATEGORIES,
                value='human',
                fullWidth=True,
                radius="xl",
                size=size,
            ),
            dmc.Text("Release Version", size="sm", fw=600,
                     style={"marginTop": "1.5rem", "marginBottom": "0.5rem"}),
            dcc.Dropdown(
                id=f'dropdown-{suffix}',
                options=REFERENCE_OPTIONS['human'],
                value=value,
                placeholder=placeholder,
                clearable=False,
            ),
        ],
    )
