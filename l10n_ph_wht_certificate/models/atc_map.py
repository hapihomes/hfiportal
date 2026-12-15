# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.
"""ATC classification used to pick the certificate form (2307 / 2306).

The sets below are transcribed from the "Schedules of Alphanumeric Tax Codes"
printed on BIR Forms 2307 and 2306 (January 2018 ENCS). Users can override the
result per tax (``account.tax.l10n_ph_wht_certificate_type`` / ``..._section``).

TODO: re-check against the current official BIR schedules when they change.
"""

CERT_2307 = '2307'
CERT_2306 = '2306'
SECTION_EWT = 'ewt'
SECTION_BUSINESS_TAX = 'business_tax'

# 2306 (final tax) -- explicitly listed on the form.
ATC_2306 = frozenset("""
WF360 WF330
WI161 WC161 WI162 WC162 WI163 WC163 WI440 WC440 WI441 WI442 WI170 WC170 WI165
WC180 WC190 WC191 WI202 WC212 WI203 WC213 WC222 WC223 WI224 WI225 WI226 WC230
WI240 WI250 WC250 WI260 WC280 WC290 WC300 WI310 WC310 WI330 WI340 WC340 WI341
WI350 WI380 WC390 WI410 WC410 WI450 WC450 WI700 WIC700
WV010 WV020 WV014 WV024 WV040 WV050
WB084 WB191 WB192 WB193 WB194
""".split())

# Not on the 2018 forms (introduced later: final withholding VAT on digital
# services / e-marketplaces). Final by nature, so default to 2306.
ATC_2306_LATER = frozenset(['WV080', 'WV100'])

# 2307 Part III "Money Payments Subject to Withholding of Business Tax".
ATC_2307_BUSINESS_TAX = frozenset("""
WB030 WB040 WB050 WB070 WB080 WB082 WB090 WB102 WB103 WB104 WB108 WB109 WB110
WB120 WB121 WB130 WB140 WB150 WB160 WB170 WB180 WB200 WB201 WB202 WB203
WB301 WB303 WV012 WV022
""".split())

# Remaining WI / WC codes are 2307 Part III-A (expanded withholding tax).
EWT_PREFIXES = ('WI', 'WC')


def classify_atc(atc):
    """Return ``(certificate_type, section)`` for an ATC code.

    ``(False, False)`` means the ATC is unknown and the tax is not certified
    until the user sets the type manually on the tax.

    :param str atc: ATC code, e.g. ``'WC516'``
    :rtype: tuple
    """
    code = (atc or '').strip().upper()
    if not code:
        return False, False
    if code in ATC_2306 or code in ATC_2306_LATER or code.startswith('WF'):
        return CERT_2306, SECTION_EWT
    if code in ATC_2307_BUSINESS_TAX:
        return CERT_2307, SECTION_BUSINESS_TAX
    if code.startswith(EWT_PREFIXES):
        return CERT_2307, SECTION_EWT
    return False, False
