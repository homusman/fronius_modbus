"""SunSpec MPPT not-implemented values must remain unavailable, not log errors."""
import ast
import asyncio
import logging
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock

ROOT = Path(__file__).parents[1] / "custom_components/fronius_modbus"
def methods(file, names):
    tree = ast.parse((ROOT / file).read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    return [n for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names]
logger = Mock()
scope = {"_LOGGER": logger, "MPPT_ADDRESS": 0}
exec(compile(ast.Module(body=methods("extmodbusclient.py", {"calculate_value", "is_numeric"}) + methods("froniusmodbusclient.py", {"read_mppt_data"}), type_ignores=[]), "fronius numeric tests", "exec"), scope)

class MpptSentinelTests(unittest.TestCase):
    def setUp(self):
        logger.reset_mock()
        self.c = SimpleNamespace()
        self.c.is_numeric = lambda value: scope["is_numeric"](self.c, value)
        self.c.calculate_value = lambda *a, **k: scope["calculate_value"](self.c, *a, **k)

    def test_typed_sentinel_is_not_an_error_and_other_65535_values_stay_valid(self):
        self.assertIsNone(self.c.calculate_value(65535, 0, 2, 0, 15000, not_implemented=65535))
        self.assertIsNone(self.c.calculate_value(100, -32768))
        self.assertEqual(self.c.calculate_value(65535, 0), 65535)
        self.assertEqual(self.c.calculate_value(0, 0, not_implemented=65535), 0)
        logger.warning.assert_not_called()
        logger.error.assert_not_called()

    def test_bad_real_value_still_reports_without_a_stack(self):
        self.assertIsNone(self.c.calculate_value(20000, 0, 2, 0, 15000, not_implemented=65535))
        logger.warning.assert_called_once()
        self.assertNotIn("stack_info", logger.warning.call_args.kwargs)

    def test_unimplemented_battery_channel_preserves_pv_and_recovers(self):
        regs = [0] * 88
        regs[19], regs[39], regs[79] = 1000, 2000, 65535
        client = SimpleNamespace(DATATYPE=SimpleNamespace(UINT16="u16", INT16="i16", UINT32="u32"))
        client.convert_from_registers = lambda values, data_type: (values[0] * 65536 + values[1]) if data_type == "u32" else values[0]
        self.c._client = client
        self.c._inverter_unit_id = 1
        self.c.get_registers = AsyncMock(return_value=regs)
        self.c.storage_configured = True
        self.c.data = {}
        for _ in range(5):
            self.assertTrue(asyncio.run(scope["read_mppt_data"](self.c)))
        self.assertEqual(self.c.data["pv_power"], 3000)
        self.assertIsNone(self.c.data["mppt4_power"])
        self.assertIsNone(self.c.data["storage_power"])
        logger.warning.assert_not_called()
        logger.error.assert_not_called()
        regs[79] = 6000
        asyncio.run(scope["read_mppt_data"](self.c))
        self.assertEqual(self.c.data["storage_power"], 6000)

if __name__ == "__main__":
    unittest.main()
