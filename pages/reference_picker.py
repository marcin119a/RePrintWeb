"""Bundled reference signature sets and the switch that picks one.

Shared by every page that offers a reference file. ``reference_picker(suffix)``
returns the component and registers its callback; the page keeps reading the
chosen file from ``dropdown-<suffix>`` (a path relative to data/signatures/).
"""
import dash_mantine_components as dmc
import pandas as pd
from dash import Input, Output, dcc, html

from main import app
from utils.utils import (FILES, DEFAULT_SIGNATURES, EXAMPLE_SIGNATURE_SETS,
                         DEFAULT_EXAMPLE_SET, load_example_merged_signatures)


def _reference_label(file):
    """'COSMIC_v3.4_SBS_GRCh38.txt' -> 'COSMIC v3.4 (GRCh38)'."""
    _, version, _, build = file.rsplit('.', 1)[0].split('_')
    organism = NON_HUMAN_BUILDS.get(build)
    return f'COSMIC {version} ({organism}, {build})' if organism else f'COSMIC {version} ({build})'


# Experimentally derived signatures.
# COSMIC files come from https://cancer.sanger.ac.uk/signatures/downloads/
EXPERIMENTAL_FILES = {
    **{
        f'experimental/COSMIC_Experimental_SBS-96_{species}_{kind}_v1.0.tsv':
            f'COSMIC Experimental v1.0: {species} ({kind.lower()})'
        for species in ('Human', 'Mouse')
        for kind in ('Filtered', 'Unfiltered')
    },
    # COSMIC publishes only unfiltered sets for these organisms.
    **{
        f'experimental/COSMIC_Experimental_SBS-96_{file}_Unfiltered_v1.0.tsv':
            f'COSMIC Experimental v1.0: {species} (unfiltered)'
        for file, species in (('Rat', 'Rat'), ('Chicken', 'Chicken'), ('C_elegans', 'C. elegans'))
    },
    'Kucab2019-sub_signature.txt': 'Kucab 2019: environmental mutagens (all profiles)',
    'paper/RePrint_Kucab2019_mutagens.txt': 'Kucab 2019: environmental mutagens (RePrint paper subset)',
    'paper/RePrint_Zou2021_repair_KO.txt': 'Zou 2021: DNA repair gene knockouts',
    'Zou2018-signatures.SBS-96.tsv': 'Zou 2018: DNA repair gene knockouts',
}

# COSMIC signatures for the mouse and rat genome builds, newest first. COSMIC
# publishes mm39 and rn7 only for v3.6.
NON_HUMAN_BUILDS = {'mm39': 'Mouse', 'mm10': 'Mouse', 'mm9': 'Mouse',
                    'rn7': 'Rat', 'rn6': 'Rat'}
NON_HUMAN_FILES = [
    f'COSMIC_{version}_SBS_{build}.txt'
    for build in NON_HUMAN_BUILDS
    for version in ('v3.6', 'v3.5', 'v3.4', 'v3.3.1', 'v3.2', 'v3.1', 'v3', 'v2', 'v1')
    if version == 'v3.6' or build not in ('mm39', 'rn7')
]

CATEGORIES = [
    {'label': 'Human Cancer Signatures', 'value': 'human'},
    {'label': 'Experimental Signatures', 'value': 'experimental'},
    {'label': 'Non-human Signatures', 'value': 'non-human'},
]
REFERENCE_OPTIONS = {
    'human': [{'label': _reference_label(f), 'value': f} for f in FILES],
    'experimental': [{'label': label, 'value': f} for f, label in EXPERIMENTAL_FILES.items()],
    'non-human': [{'label': _reference_label(f), 'value': f} for f in NON_HUMAN_FILES],
}
REFERENCE_DEFAULTS = {
    'human': DEFAULT_SIGNATURES,
    'experimental': next(iter(EXPERIMENTAL_FILES)),
    'non-human': 'COSMIC_v3.4_SBS_mm10.txt',
}

# Published datasets (one or more files merged on Type), offered as a fourth
# category on pages that ask for it. Their dropdown values carry this prefix.
DATASET_PREFIX = 'dataset:'
DATASET_CATEGORY = {'label': 'Published Datasets', 'value': 'published'}
REFERENCE_OPTIONS['published'] = [
    {'label': spec['label'], 'value': DATASET_PREFIX + key}
    for key, spec in EXAMPLE_SIGNATURE_SETS.items()
]
REFERENCE_DEFAULTS['published'] = DATASET_PREFIX + DEFAULT_EXAMPLE_SET


def load_reference(value):
    """Signature matrix (indexed by Type) behind a dropdown value."""
    if value.startswith(DATASET_PREFIX):
        df, _ = load_example_merged_signatures(example_set=value[len(DATASET_PREFIX):])
        return df.set_index('Type')
    return pd.read_csv(f'data/signatures/{value}', sep='\t', index_col=0)


# Signature names of every bundled file, keyed like the dropdown values.
SIGNATURE_NAMES = {
    file: pd.read_csv(f'data/signatures/{file}', sep='\t', nrows=0).columns[1:].to_list()
    for file in [*FILES, *EXPERIMENTAL_FILES, *NON_HUMAN_FILES]
}
SIGNATURE_NAMES.update({
    option['value']: load_reference(option['value']).columns.to_list()
    for option in REFERENCE_OPTIONS['published']
})

# Styles for the whole picker, for pages that hide it while uploads are active.
PICKER_VISIBLE = {'display': 'block', 'marginTop': '1.5rem'}
PICKER_HIDDEN = {'display': 'none'}


def reference_picker(suffix, size="md", value=DEFAULT_SIGNATURES, placeholder=None,
                     datasets=False):
    """Category switch plus 'Release Version' dropdown.

    Component ids: ``reference-picker-<suffix>`` (wrapper),
    ``signature-category-<suffix>`` (switch), ``dropdown-<suffix>`` (file).

    With ``datasets=True`` the switch also offers the published datasets; the
    page must then read the dropdown value through ``load_reference``.
    """
    @app.callback(
        [Output(f'dropdown-{suffix}', 'options'),
         Output(f'dropdown-{suffix}', 'value'),
         Output(f'dropdown-label-{suffix}', 'children')],
        Input(f'signature-category-{suffix}', 'value'),
        prevent_initial_call=True,
    )
    def set_category(category):
        label = "Dataset" if category == 'published' else "Release Version"
        return REFERENCE_OPTIONS[category], REFERENCE_DEFAULTS[category], label

    if datasets:
        @app.callback(
            Output(f'dataset-blurb-{suffix}', 'children'),
            Input(f'dropdown-{suffix}', 'value'),
        )
        def describe_dataset(selected):
            if not selected or not selected.startswith(DATASET_PREFIX):
                return ''
            return EXAMPLE_SIGNATURE_SETS[selected[len(DATASET_PREFIX):]]['blurb']

    return html.Div(
        id=f'reference-picker-{suffix}',
        style=PICKER_VISIBLE,
        children=[
            dmc.SegmentedControl(
                id=f'signature-category-{suffix}',
                data=CATEGORIES + [DATASET_CATEGORY] if datasets else CATEGORIES,
                value='human',
                fullWidth=True,
                radius="xl",
                size=size,
            ),
            dmc.Text("Release Version", id=f'dropdown-label-{suffix}', size="sm", fw=600,
                     style={"marginTop": "1.5rem", "marginBottom": "0.5rem"}),
            dcc.Dropdown(
                id=f'dropdown-{suffix}',
                options=REFERENCE_OPTIONS['human'],
                value=value,
                placeholder=placeholder,
                clearable=False,
            ),
            dmc.Text(id=f'dataset-blurb-{suffix}', size="xs", c="dimmed",
                     style={"marginTop": "0.5rem"}),
        ],
    )
