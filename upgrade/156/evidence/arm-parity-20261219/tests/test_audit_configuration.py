import tempfile
import unittest
from pathlib import Path
from audit_configuration import compare, read_args


class ParityGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = [Path(self.temp.name) / arch for arch in ('x64', 'arm64')]
        for path in self.paths:
            (path / 'gen/media').mkdir(parents=True)
            (path / 'args.gn').write_text(f'target_os = "aros"\ntarget_cpu = "{path.name}"\nenable_pdf = true\n')
            (path / 'gen/media/media_buildflags.h').write_text(
                f'#define BUILDFLAG_INTERNAL_CDM_PLATFORM_SPECIFIC_PATH() ("_platform_specific/aros_{path.name}")\n'
                '#define BUILDFLAG_INTERNAL_ENABLE_FFMPEG() (1)\n')

    def test_matching_configuration_is_not_runtime_proof(self):
        result = compare(*self.paths)
        self.assertEqual(result['configuration_parity'], 'PASS')
        self.assertEqual(result['runtime_parity'], 'NOT_ASSESSED')

    def test_disabled_feature_is_rejected(self):
        path = self.paths[1] / 'args.gn'
        path.write_text(path.read_text().replace('enable_pdf = true', 'enable_pdf = false'))
        self.assertEqual(compare(*self.paths)['configuration_parity'], 'FAIL')

    def test_generated_feature_mismatch_is_rejected(self):
        path = self.paths[1] / 'gen/media/media_buildflags.h'
        path.write_text(path.read_text().replace('ENABLE_FFMPEG() (1)', 'ENABLE_FFMPEG() (0)'))
        self.assertEqual(compare(*self.paths)['configuration_parity'], 'FAIL')

    def test_missing_header_is_rejected(self):
        (self.paths[1] / 'gen/media/media_buildflags.h').unlink()
        self.assertEqual(compare(*self.paths)['configuration_parity'], 'FAIL')

    def test_arbitrary_architecture_substitution_is_not_allowed(self):
        for path in self.paths:
            with (path / 'gen/media/media_buildflags.h').open('a') as f:
                f.write(f'#define OTHER_FEATURE() ("{path.name}")\n')
        self.assertEqual(compare(*self.paths)['configuration_parity'], 'FAIL')

    def test_complex_gn_is_not_silently_misparsed(self):
        path = self.paths[0] / 'args.gn'
        path.write_text('enable_pdf = target_cpu == "x64"\n')
        with self.assertRaises(ValueError):
            read_args(path)

    def test_v8_wasm_cannot_be_disabled_by_architecture_exception(self):
        for path in self.paths:
            (path / 'obj/v8').mkdir(parents=True)
            architecture = 'X64' if path.name == 'x64' else 'ARM64'
            (path / 'obj/v8/v8_base_without_compiler.ninja').write_text(
                'defines = -DV8_TARGET_OS_AROS -DV8_TARGET_ARCH_' + architecture +
                ' -DV8_ENABLE_WEBASSEMBLY -DV8_ENABLE_TURBOFAN -DV8_INTL_SUPPORT\n')
        self.assertEqual(compare(*self.paths, mode='v8')['configuration_parity'], 'PASS')
        path = self.paths[1] / 'obj/v8/v8_base_without_compiler.ninja'
        path.write_text(path.read_text().replace(' -DV8_ENABLE_WEBASSEMBLY', ''))
        self.assertEqual(compare(*self.paths, mode='v8')['configuration_parity'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
