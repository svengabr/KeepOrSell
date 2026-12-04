"""Tests for the translations (Locales.lua) and the header font a locale may pick (Style.lua)."""
import re
import unittest

from addon import load

FORMAT = re.compile(r"%[-\d.]*[a-zA-Z%]")


def texts(locale):
    stubs = "function GetLocale() return '%s' end" % locale
    rt, ns = load(("Locales.lua",), stubs)
    return {k: v for k, v in ns.L.items() if isinstance(v, str)}


class LocaleTests(unittest.TestCase):
    def test_every_locale_translates_every_text_with_the_same_format(self):
        english = texts("enUS")
        for locale in ("deDE", "zhCN"):
            translated = texts(locale)
            for key, text in english.items():
                self.assertEqual(FORMAT.findall(translated[key]), FORMAT.findall(text), (locale, key))

    def test_zhcn_overrides_every_english_text(self):
        english, chinese = texts("enUS"), texts("zhCN")
        # names and markers that read the same in every language
        same = {"HELP_BUTTON", "HINT_COUNT", "HINT_UNSTACKED_ITEM", "ALTS_SKILL", "SETUP_SCRAP", "SETUP_QUESTIE",
                "TIP_TSM", "TIP_LEDGER", "HELP_KEEP_COMMAND_KEY"}
        untranslated = [k for k, v in english.items() if chinese[k] == v and k not in same]
        self.assertEqual(untranslated, [])

    def test_zhcn_stale_hint_names_days_then_items(self):
        hint = texts("zhCN")["HINT_STALE"] % (3, 12)
        self.assertIn("3 天", hint)
        self.assertIn("12 件", hint)

    def test_only_zhcn_names_a_header_font(self):
        self.assertNotIn("HEADER_FONT", texts("enUS"))
        self.assertNotIn("HEADER_FONT", texts("deDE"))
        self.assertEqual(texts("zhCN")["HEADER_FONT"], "Fonts\\ARKai_T.ttf")


class HeaderFontTests(unittest.TestCase):
    def setUp(self):
        self.rt, self.ns = load(("Locales.lua", "Style.lua"))
        self.pick = self.ns.Style.PickHeaderFont

    def test_morpheus_without_a_locale_font(self):
        self.assertEqual(self.ns.Style.HEADER_FONT, "Fonts\\MORPHEUS.TTF")
        self.assertEqual(self.pick(None, self.rt.eval("function() return true end")), "Fonts\\MORPHEUS.TTF")

    def test_locale_font_when_it_loads(self):
        self.assertEqual(self.pick("Fonts\\ARKai_T.ttf", self.rt.eval("function() return true end")),
                         "Fonts\\ARKai_T.ttf")

    def test_morpheus_when_the_locale_font_fails_or_errors(self):
        self.assertEqual(self.pick("Fonts\\ARKai_T.ttf", self.rt.eval("function() return false end")),
                         "Fonts\\MORPHEUS.TTF")
        self.assertEqual(self.pick("Fonts\\ARKai_T.ttf", self.rt.eval("function() error('no font') end")),
                         "Fonts\\MORPHEUS.TTF")

    def test_zhcn_client_probes_the_font_with_set_font(self):
        frames = """
        FONT_LOADS = true
        UIParent = {CreateFontString = function()
          local font
          return {Hide = function() end,
            SetFont = function(self, path) if FONT_LOADS then font = path end return FONT_LOADS end,
            GetFont = function() return font end}
        end}
        function GetLocale() return 'zhCN' end
        """
        _, ns = load(("Locales.lua", "Style.lua"), frames)
        self.assertEqual(ns.Style.HEADER_FONT, "Fonts\\ARKai_T.ttf")
        _, ns = load(("Locales.lua", "Style.lua"), frames.replace("FONT_LOADS = true", "FONT_LOADS = false"))
        self.assertEqual(ns.Style.HEADER_FONT, "Fonts\\MORPHEUS.TTF")


if __name__ == "__main__":
    unittest.main()
