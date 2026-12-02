"""Antigravity's native layout, modular rules and serverUrl MCP contract."""
import json
import os
import shlex
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
URLS = {
    'mem0': 'https://mem0.example.com/mcp',
    'recallium': 'https://recallium.example.com/mcp',
}


class AntigravityHarness:
    ext = 'ps1'
    shell = shutil.which('pwsh')

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='antigravity profile ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / 'home'
        self.home.mkdir()
        self.native = self.home / '.gemini/config'
        self.target = self.native / 'mcp_config.json'
        self.env = {**os.environ, 'HOME': str(self.home), 'USERPROFILE': str(self.home),
                    'APPDATA': str(self.root / 'runtime/roaming'),
                    'LOCALAPPDATA': str(self.root / 'runtime/local'),
                    'PYTHONIOENCODING': 'utf-8'}
        for key in ('ANTIGRAVITY_HOME', 'CODEX_HOME', 'CODEBUDDY_CONFIG_DIR'):
            self.env.pop(key, None)
        for key in ('CACHE', 'DATA', 'CONFIG', 'STATE'):
            self.env['XDG_' + key + '_HOME'] = str(self.root / 'runtime' / key.lower())

    def run_component(self, component, *args):
        prefix = [self.shell, '-NoProfile', '-File'] if self.ext == 'ps1' else [self.shell]
        return subprocess.run([*prefix, str(ROOT / ('scripts/install.' + self.ext)), component,
                               *map(str, args)], cwd=self.root, env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=30)

    def ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_preview_does_not_create_native_home(self):
        self.ok(self.run_component('antigravity-merge', '--dry-run', '--mcp-keep'))
        self.assertFalse((self.home / '.gemini').exists())

    def test_native_mcp_and_home_override(self):
        custom = self.root / 'custom config'
        self.ok(self.run_component('antigravity-merge', '--apply', '--mcp-keep',
                                   '--antigravity-home', custom,
                                   '--recallium-url', URLS['recallium'],
                                   '--mem0-url', URLS['mem0']))
        data = json.loads((custom / 'mcp_config.json').read_text())['mcpServers']
        self.assertEqual({name: data[name]['serverUrl'] for name in URLS}, URLS)
        self.assertEqual(data['gitnexus'], {'command': 'gitnexus', 'args': ['mcp']})
        self.assertNotIn('url', data['mem0'])
        self.assertNotIn('transport', data['mem0'])
        self.assertFalse((self.home / '.gemini').exists())

    def test_keep_aliases_options_and_on_demand_backup_then_explicit_override(self):
        self.native.mkdir(parents=True)
        original = {'personal': True, 'mcpServers': {
            'mem0': {'url': 'https://old.example/mem0', 'headers': {'X-Test': 'kept'}},
            'recallium': {'serverUrl': 'https://old.example/recallium', 'disabled': True},
            'custom': {'command': 'echo', 'args': ['keep']}}}
        raw = json.dumps(original).encode()
        self.target.write_bytes(raw)
        self.ok(self.run_component('antigravity-merge', '--apply', '--mcp-keep'))
        data = json.loads(self.target.read_text())
        self.assertTrue(data['personal'])
        for name in original['mcpServers']:
            self.assertEqual(data['mcpServers'][name], original['mcpServers'][name])
        backups = list((self.native / '.ai-workflow-backups').glob('mcp_config.json.*.bak'))
        self.assertTrue(any(path.read_bytes() == raw for path in backups))
        self.ok(self.run_component('antigravity-merge', '--apply', '--mcp-overwrite',
                                   '--recallium-url', URLS['recallium'],
                                   '--mem0-url', 'https://custom.example/mem0'))
        data = json.loads(self.target.read_text())
        self.assertEqual(data['mcpServers']['mem0']['serverUrl'], 'https://custom.example/mem0')
        self.assertEqual(data['mcpServers']['recallium']['serverUrl'], URLS['recallium'])
        self.assertEqual(data['mcpServers']['custom'], original['mcpServers']['custom'])

    def test_invalid_input_fails_without_overwriting(self):
        self.native.mkdir(parents=True)
        self.target.write_bytes(b'{invalid')
        result = self.run_component('antigravity-merge', '--apply', '--mcp-keep')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.target.read_bytes(), b'{invalid')
        self.target.write_bytes(b'{"personal":true}')
        result = self.run_component('antigravity-merge', '--apply', '--mcp-keep',
                                    '--mem0-url', 'http://public.example/mcp')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.target.read_bytes(), b'{"personal":true}')

    def test_native_modular_rule_preserves_other_files(self):
        rule = self.native / 'rules/ai-workflow-global.md'
        self.native.mkdir(parents=True)
        gemini = self.home / '.gemini/GEMINI.md'
        gemini.write_bytes(b'personal global guide\n')
        self.ok(self.run_component('agents', '--dry-run', '--agents-home', self.native, '--antigravity-rule'))
        self.assertFalse(rule.exists())
        args = ('--apply', '--agents-home', self.native, '--antigravity-rule')
        self.ok(self.run_component('agents', *args))
        text = rule.read_text(encoding='utf-8')
        _, metadata, body = text.split('---', 2)
        self.assertEqual(yaml.safe_load(metadata)['trigger'], 'always_on')
        self.assertEqual(body.lstrip(), (ROOT / 'agents/AGENTS.global.md').read_text(encoding='utf-8'))
        self.assertEqual(gemini.read_bytes(), b'personal global guide\n')
        # Re-applying unchanged rule is idempotent and avoids redundant backups.
        second = self.run_component('agents', *args)
        self.ok(second)
        self.assertIn('UNCHANGED:', second.stdout)
        self.assertFalse((self.native / '.ai-workflow-backups').exists())
        # Mutating an existing rule backs up the prior version.
        rule.write_bytes(b'old custom package rule\n')
        self.ok(self.run_component('agents', *args))
        self.assertTrue(list((self.native / '.ai-workflow-backups').glob('ai-workflow-global.md.*.bak')))

    def test_real_full_profile_installs_package_and_keeps_independent_state(self):
        source = (ROOT / ('scripts/install.' + self.ext)).read_text(encoding='utf-8')
        if self.ext == 'ps1':
            source = source.split('# --- entry ---', 1)[0]
            scripts = str(ROOT / 'scripts').replace("'", "''")
            source = f"$script:profileScripts = '{scripts}'\n" + source.replace('$PSScriptRoot', '$script:profileScripts')
            source += '\nfunction Test-InstallLibStdinTty { return $false }\nfunction Test-PromptReplaceIfNeeded { return $true }\nInstall-ProfileAntigravity\n'
            prefix = [self.shell, '-NoProfile', '-File']
        else:
            source = source.split('if (($# == 0)); then', 1)[0]
            source = source.replace('script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"',
                                    'script_dir=' + shlex.quote(str(ROOT / 'scripts')), 1)
            source += '\nprompt_replace_if_needed() { return 0; }\ninstall_profile_antigravity\n'
            prefix = [self.shell]
        harness = self.root / ('full-profile.' + self.ext)
        harness.write_text(source, encoding='utf-8')
        self.native.mkdir(parents=True)
        settings = self.native / 'config.json'
        settings.write_bytes(b'{"personal":"keep"}')
        personal = self.native / 'skills/local-personal/SKILL.md'
        personal.parent.mkdir(parents=True)
        personal.write_bytes(b'---\nname: local-personal\ndescription: Personal.\n---\n')
        result = subprocess.run([*prefix, str(harness)], env=self.env, cwd=self.root,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False, timeout=60)
        self.ok(result)
        names = yaml.safe_load((ROOT / 'manifest.yaml').read_text())['skills']
        self.assertTrue(all((self.native / 'skills' / name / 'SKILL.md').is_file() for name in names))
        self.assertTrue((self.native / 'config/defaults.yaml').is_file())
        self.assertTrue((self.native / 'rules/ai-workflow-global.md').is_file())
        self.assertEqual(settings.read_bytes(), b'{"personal":"keep"}')
        self.assertTrue(personal.exists())
        servers = json.loads(self.target.read_text())['mcpServers']
        self.assertEqual(servers, {'gitnexus': {'command': 'gitnexus', 'args': ['mcp']}})


@unittest.skipUnless(shutil.which('pwsh'), 'PowerShell required')
class AntigravityPowerShellTests(AntigravityHarness, unittest.TestCase):
    pass


@unittest.skipUnless(os.name != 'nt' and shutil.which('bash'), 'Native Unix Bash required')
class AntigravityBashTests(AntigravityHarness, unittest.TestCase):
    ext = 'sh'
    shell = shutil.which('bash')


class AntigravityDiscoveryTests(unittest.TestCase):
    def test_canonical_and_legacy_skill_collision_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            source = ROOT / 'skills/code-review'
            canonical = home / '.gemini/config/skills/code-review'
            shutil.copytree(source, canonical)
            command = [sys.executable, str(ROOT / 'scripts/lib/skill_catalog.py'), 'audit',
                       '--home', str(home), '--host', 'antigravity', '--json']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('code-review', json.loads(result.stdout)['hosts']['antigravity']['managed_identities'])
            legacy = home / '.gemini/skills/old-review'
            shutil.copytree(source, legacy)
            (legacy / 'SKILL.md').write_text(
                (legacy / 'SKILL.md').read_text(encoding='utf-8') + '\n# diverging copy\n',
                encoding='utf-8',
            )
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(json.loads(result.stdout)['conflicts'])
