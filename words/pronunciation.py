"""词以类聚课程和练习使用两侧带斜线的英式宽式音标。"""
import re


def valid_word_ipa(value):
    return (isinstance(value, str)
            and re.fullmatch(r"/[aeiouæɑɒɔəɜɪʊʌbdfghjklmnprstvwzðŋɡʃʒθˈˌː]+/", value) is not None
            and re.search(r"[aeiouæɑɒɔəɜɪʊʌ]", value) is not None)
