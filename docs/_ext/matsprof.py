from __future__ import annotations

from docutils import nodes

from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxRole
from sphinx.util.typing import ExtensionMetadata


class MatSprof(SphinxRole):

    def run(self) -> tuple[list[nodes.Node], list[nodes.system_message]]:

        commit = '9c39233022c7c74ce981ff4fec4eeed6020e54d2'
        baseuri = f'https://github.com/euroargodev/matsprof/blob/{commit}/src'

        mod_name = self.text.split(":")[0]
        fct_name = self.text.split(":")[1]
        mod_lines = self.text.split(":")[2]
        url = f"{baseuri}/create_mono_cycle_synthetic_profile.m#{mod_lines}"
        if mod_name == 'multi':
            url = f"{baseuri}/create_multi_cycle_synthetic_profile.m#{mod_lines}"

        node = nodes.reference("",
                               f"MatSprof({fct_name}: ",
                               nodes.inline(text=f"{mod_lines})"),
                               internal=False,
                               refuri=url)

        return [node], []


def setup(app: Sphinx) -> ExtensionMetadata:
    app.add_role('matsprof', MatSprof())

    return {
        'version': '0.1',
        'parallel_read_safe': True,
        'parallel_write_safe': True,
    }
