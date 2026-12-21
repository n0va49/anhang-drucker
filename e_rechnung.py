"""E-Rechnungen (XRechnung / EN 16931) lesbar machen.

Unterstützt beide in Deutschland zulässigen XML-Syntaxen:
  * UBL 2.1 (Invoice, CreditNote)
  * UN/CEFACT Cross Industry Invoice (CII, wie in XRechnung-CII und ZUGFeRD/Factur-X)

parse(daten) liefert ein einfaches dict, to_html(rechnung) eine druckfertige
HTML-Seite (für QTextDocument). Rechtlich maßgeblich bleibt immer die XML-Datei.
"""
import html
import re
import xml.etree.ElementTree as ET

MAX_BYTES = 20 * 1024 * 1024

UBL_ROOTS = ('Invoice', 'CreditNote')
CII_ROOT = 'CrossIndustryInvoice'

TYPCODES = {
    '380': 'Rechnung', '381': 'Gutschrift', '383': 'Belastungsanzeige', '384': 'Rechnungskorrektur',
    '386': 'Vorauszahlungsrechnung', '389': 'Gutschrift (Selbstfakturierung)', '326': 'Teilrechnung',
    '875': 'Abschlagsrechnung (Bau)', '876': 'Teilschlussrechnung (Bau)', '877': 'Schlussrechnung (Bau)',
    '261': 'Selbstfakturierte Gutschrift', '262': 'Gutschrift', '751': 'Rechnungsinformation',
}
ZAHLARTEN = {
    '10': 'Bar', '20': 'Scheck', '30': 'Überweisung', '31': 'Überweisung', '42': 'Zahlung auf Bankkonto',
    '48': 'Kartenzahlung', '49': 'Lastschrift', '54': 'Kreditkarte', '55': 'Debitkarte',
    '57': 'Dauerauftrag', '58': 'SEPA-Überweisung', '59': 'SEPA-Lastschrift', '97': 'Verrechnung',
    '1': 'Nicht angegeben', 'ZZZ': 'Sonstige',
}
EINHEITEN = {
    'C62': 'Stk.', 'H87': 'Stk.', 'XPP': 'Stk.', 'EA': 'Stk.', 'HUR': 'Std.', 'MIN': 'Min.', 'DAY': 'Tag(e)',
    'WEE': 'Woche(n)', 'MON': 'Monat(e)', 'ANN': 'Jahr(e)', 'KGM': 'kg', 'GRM': 'g', 'TNE': 't',
    'MTR': 'm', 'KMT': 'km', 'CMT': 'cm', 'MMT': 'mm', 'MTK': 'm²', 'MTQ': 'm³', 'LTR': 'l', 'MLT': 'ml',
    'SET': 'Satz', 'LS': 'pauschal', 'P1': '%', 'KWH': 'kWh', 'E48': 'Leistung', 'PR': 'Paar',
    'XBX': 'Karton', 'XPK': 'Paket', 'XPA': 'Packung', 'XRO': 'Rolle', 'XBO': 'Flasche',
}
STEUERKAT = {
    'S': 'Normalsatz', 'Z': 'Nullsatz', 'E': 'steuerbefreit', 'AE': 'Steuerschuldnerschaft des Leistungsempfängers',
    'K': 'innergemeinschaftliche Lieferung', 'G': 'Ausfuhr', 'O': 'nicht steuerbar', 'L': 'Kanarische Inseln',
    'M': 'Ceuta/Melilla',
}
LAENDER = {'DE': 'Deutschland', 'AT': 'Österreich', 'CH': 'Schweiz', 'NL': 'Niederlande', 'BE': 'Belgien',
           'FR': 'Frankreich', 'LU': 'Luxemburg', 'DK': 'Dänemark', 'PL': 'Polen', 'CZ': 'Tschechien',
           'IT': 'Italien', 'ES': 'Spanien', 'GB': 'Vereinigtes Königreich', 'US': 'USA'}


class KeineERechnung(ValueError):
    pass


# --------------------------------------------------------------- Einlesen ----

def _strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and '}' in el.tag:
            el.tag = el.tag.split('}', 1)[1]
        if el.attrib:
            for k in list(el.attrib):
                if '}' in k:
                    el.attrib[k.split('}', 1)[1]] = el.attrib.pop(k)
    return root


def _parse_xml(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    if len(data) > MAX_BYTES:
        raise KeineERechnung('Datei zu groß')
    head = data[:4096].lower()
    if b'<!doctype' in head or b'<!entity' in data.lower():
        raise KeineERechnung('DTD/Entities sind in E-Rechnungen nicht erlaubt')
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise KeineERechnung(f'Kein gültiges XML: {e}')
    return _strip_ns(root)


def art(data):
    """'UBL', 'CII' oder None – schnelle Prüfung, ob die Daten eine E-Rechnung sind."""
    try:
        if isinstance(data, str):
            data = data.encode('utf-8')
        head = data[:6000]
        m = re.search(rb'<(?:[A-Za-z_][\w.-]*:)?(Invoice|CreditNote|CrossIndustryInvoice)[\s>/]', head)
        if not m:
            return None
        root = _parse_xml(data)
    except Exception:
        return None
    if root.tag in UBL_ROOTS:
        return 'UBL'
    if root.tag == CII_ROOT:
        return 'CII'
    return None


def ist_e_rechnung(data):
    return art(data) is not None


def _t(el, path, default=''):
    if el is None:
        return default
    x = el.find(path)
    if x is None or x.text is None:
        return default
    return x.text.strip()


def _a(el, path, attr, default=''):
    if el is None:
        return default
    x = el.find(path)
    if x is None:
        return default
    return (x.get(attr) or default).strip()


def _all(el, path):
    return [] if el is None else el.findall(path)


def _datum(s):
    s = (s or '').strip()
    m = re.match(r'^(\d{4})-?(\d{2})-?(\d{2})', s)
    if m:
        return f'{m.group(3)}.{m.group(2)}.{m.group(1)}'
    return s


def _partei_ubl(p):
    if p is None:
        return {}
    adr = p.find('PostalAddress')
    return {
        'name': _t(p, 'PartyLegalEntity/RegistrationName') or _t(p, 'PartyName/Name'),
        'handelsname': _t(p, 'PartyName/Name'),
        'strasse': _t(adr, 'StreetName'),
        'zusatz': ' '.join(x for x in (_t(adr, 'AdditionalStreetName'), _t(adr, 'AddressLine/Line')) if x),
        'plz': _t(adr, 'PostalZone'),
        'ort': _t(adr, 'CityName'),
        'land': _t(adr, 'Country/IdentificationCode'),
        'ustid': next((_t(t, 'CompanyID') for t in _all(p, 'PartyTaxScheme')
                       if _t(t, 'TaxScheme/ID').upper() == 'VAT'), ''),
        'steuernr': next((_t(t, 'CompanyID') for t in _all(p, 'PartyTaxScheme')
                          if _t(t, 'TaxScheme/ID').upper() != 'VAT'), ''),
        'register': _t(p, 'PartyLegalEntity/CompanyID'),
        'kontakt': _t(p, 'Contact/Name'),
        'telefon': _t(p, 'Contact/Telephone'),
        'email': _t(p, 'Contact/ElectronicMail'),
        'elektr_adresse': _t(p, 'EndpointID'),
    }


def _parse_ubl(r):
    credit = r.tag == 'CreditNote'
    line_tag = 'CreditNoteLine' if credit else 'InvoiceLine'
    qty_tag = 'CreditedQuantity' if credit else 'InvoicedQuantity'
    rech = {
        'syntax': 'UBL',
        'nummer': _t(r, 'ID'),
        'datum': _datum(_t(r, 'IssueDate')),
        'faellig': _datum(_t(r, 'DueDate') or _t(r, 'PaymentMeans/PaymentDueDate')),
        'typ': _t(r, 'CreditNoteTypeCode' if credit else 'InvoiceTypeCode') or ('381' if credit else '380'),
        'waehrung': _t(r, 'DocumentCurrencyCode') or 'EUR',
        'leitweg': _t(r, 'BuyerReference'),
        'bestellung': _t(r, 'OrderReference/ID'),
        'vertrag': _t(r, 'ContractDocumentReference/ID'),
        'projekt': _t(r, 'ProjectReference/ID'),
        'vorrechnung': _t(r, 'BillingReference/InvoiceDocumentReference/ID'),
        'zeitraum': (_datum(_t(r, 'InvoicePeriod/StartDate')), _datum(_t(r, 'InvoicePeriod/EndDate'))),
        'lieferdatum': _datum(_t(r, 'Delivery/ActualDeliveryDate')),
        'notizen': [x.text.strip() for x in _all(r, 'Note') if x.text and x.text.strip()],
        'verkaeufer': _partei_ubl(r.find('AccountingSupplierParty/Party')),
        'kaeufer': _partei_ubl(r.find('AccountingCustomerParty/Party')),
        'zahlungsbedingungen': ' '.join(x.text.strip() for x in _all(r, 'PaymentTerms/Note') if x.text),
        'zahlungen': [],
        'positionen': [],
        'zu_abschlaege': [],
        'steuern': [],
        'summen': {},
        'anlagen': [],
    }
    for pm in _all(r, 'PaymentMeans'):
        rech['zahlungen'].append({
            'art': _t(pm, 'PaymentMeansCode'),
            'art_text': _a(pm, 'PaymentMeansCode', 'name'),
            'verwendungszweck': _t(pm, 'PaymentID'),
            'iban': _t(pm, 'PayeeFinancialAccount/ID'),
            'inhaber': _t(pm, 'PayeeFinancialAccount/Name'),
            'bic': _t(pm, 'PayeeFinancialAccount/FinancialInstitutionBranch/ID'),
            'mandat': _t(pm, 'PaymentMandate/ID'),
            'lastschrift_konto': _t(pm, 'PaymentMandate/PayerFinancialAccount/ID'),
            'karte': _t(pm, 'CardAccount/PrimaryAccountNumberID'),
        })
    for ac in _all(r, 'AllowanceCharge'):
        rech['zu_abschlaege'].append({
            'zuschlag': _t(ac, 'ChargeIndicator').lower() == 'true',
            'grund': _t(ac, 'AllowanceChargeReason') or _t(ac, 'AllowanceChargeReasonCode'),
            'betrag': _t(ac, 'Amount'),
            'satz': _t(ac, 'TaxCategory/Percent'),
        })
    for tt in _all(r, 'TaxTotal'):
        for st in _all(tt, 'TaxSubtotal'):
            rech['steuern'].append({
                'basis': _t(st, 'TaxableAmount'), 'betrag': _t(st, 'TaxAmount'),
                'kat': _t(st, 'TaxCategory/ID'), 'satz': _t(st, 'TaxCategory/Percent'),
                'grund': _t(st, 'TaxCategory/TaxExemptionReason'),
            })
    lm = r.find('LegalMonetaryTotal')
    steuer_gesamt = ''
    for tt in _all(r, 'TaxTotal'):
        if _a(tt, 'TaxAmount', 'currencyID') in ('', rech['waehrung']):
            steuer_gesamt = _t(tt, 'TaxAmount')
            break
    rech['summen'] = {
        'positionen': _t(lm, 'LineExtensionAmount'), 'abschlaege': _t(lm, 'AllowanceTotalAmount'),
        'zuschlaege': _t(lm, 'ChargeTotalAmount'), 'netto': _t(lm, 'TaxExclusiveAmount'),
        'steuer': steuer_gesamt, 'brutto': _t(lm, 'TaxInclusiveAmount'),
        'bezahlt': _t(lm, 'PrepaidAmount'), 'rundung': _t(lm, 'PayableRoundingAmount'),
        'zahlbar': _t(lm, 'PayableAmount'),
    }
    for ln in _all(r, line_tag):
        pos = {
            'nr': _t(ln, 'ID'),
            'name': _t(ln, 'Item/Name'),
            'beschreibung': _t(ln, 'Item/Description'),
            'artikelnr': _t(ln, 'Item/SellersItemIdentification/ID'),
            'menge': _t(ln, qty_tag),
            'einheit': _a(ln, qty_tag, 'unitCode'),
            'preis': _t(ln, 'Price/PriceAmount'),
            'preis_basis': _t(ln, 'Price/BaseQuantity'),
            'netto': _t(ln, 'LineExtensionAmount'),
            'satz': _t(ln, 'Item/ClassifiedTaxCategory/Percent'),
            'kat': _t(ln, 'Item/ClassifiedTaxCategory/ID'),
            'zeitraum': (_datum(_t(ln, 'InvoicePeriod/StartDate')), _datum(_t(ln, 'InvoicePeriod/EndDate'))),
            'notiz': _t(ln, 'Note'),
            'merkmale': [(_t(p, 'Name'), _t(p, 'Value')) for p in _all(ln, 'Item/AdditionalItemProperty')],
        }
        rech['positionen'].append(pos)
    for d in _all(r, 'AdditionalDocumentReference'):
        obj = d.find('Attachment/EmbeddedDocumentBinaryObject')
        rech['anlagen'].append({
            'id': _t(d, 'ID'), 'beschreibung': _t(d, 'DocumentDescription'),
            'datei': (obj.get('filename') if obj is not None else '') or '',
            'mime': (obj.get('mimeCode') if obj is not None else '') or '',
            'daten': (obj.text or '').strip() if obj is not None else '',
            'url': _t(d, 'Attachment/ExternalReference/URI'),
        })
    return rech


def _partei_cii(p):
    if p is None:
        return {}
    adr = p.find('PostalTradeAddress')
    ust = ''
    stnr = ''
    for reg in _all(p, 'SpecifiedTaxRegistration'):
        rid = reg.find('ID')
        if rid is None or not rid.text:
            continue
        if (rid.get('schemeID') or '').upper() == 'VA':
            ust = rid.text.strip()
        else:
            stnr = rid.text.strip()
    return {
        'name': _t(p, 'Name'),
        'handelsname': _t(p, 'SpecifiedLegalOrganization/TradingBusinessName'),
        'strasse': _t(adr, 'LineOne'),
        'zusatz': ' '.join(x for x in (_t(adr, 'LineTwo'), _t(adr, 'LineThree')) if x),
        'plz': _t(adr, 'PostcodeCode'),
        'ort': _t(adr, 'CityName'),
        'land': _t(adr, 'CountryID'),
        'ustid': ust,
        'steuernr': stnr,
        'register': _t(p, 'SpecifiedLegalOrganization/ID'),
        'kontakt': _t(p, 'DefinedTradeContact/PersonName') or _t(p, 'DefinedTradeContact/DepartmentName'),
        'telefon': _t(p, 'DefinedTradeContact/TelephoneUniversalCommunication/CompleteNumber'),
        'email': _t(p, 'DefinedTradeContact/EmailURIUniversalCommunication/URIID'),
        'elektr_adresse': _t(p, 'URIUniversalCommunication/URIID'),
    }


def _cii_datum(el, path):
    return _datum(_t(el, path))


def _parse_cii(r):
    doc = r.find('ExchangedDocument')
    tx = r.find('SupplyChainTradeTransaction')
    ag = tx.find('ApplicableHeaderTradeAgreement') if tx is not None else None
    de = tx.find('ApplicableHeaderTradeDelivery') if tx is not None else None
    se = tx.find('ApplicableHeaderTradeSettlement') if tx is not None else None
    waehrung = _t(se, 'InvoiceCurrencyCode') or 'EUR'
    faellig = ''
    zb = []
    for pt in _all(se, 'SpecifiedTradePaymentTerms'):
        if _t(pt, 'Description'):
            zb.append(_t(pt, 'Description'))
        faellig = faellig or _cii_datum(pt, 'DueDateDateTime/DateTimeString')
    ms = se.find('SpecifiedTradeSettlementHeaderMonetarySummation') if se is not None else None
    steuer = ''
    if ms is not None:
        for x in ms.findall('TaxTotalAmount'):
            if (x.get('currencyID') or waehrung) == waehrung and x.text:
                steuer = x.text.strip()
                break
    rech = {
        'syntax': 'CII',
        'nummer': _t(doc, 'ID'),
        'datum': _cii_datum(doc, 'IssueDateTime/DateTimeString'),
        'faellig': faellig,
        'typ': _t(doc, 'TypeCode') or '380',
        'waehrung': waehrung,
        'leitweg': _t(ag, 'BuyerReference'),
        'bestellung': _t(ag, 'BuyerOrderReferencedDocument/IssuerAssignedID'),
        'vertrag': _t(ag, 'ContractReferencedDocument/IssuerAssignedID'),
        'projekt': _t(ag, 'SpecifiedProcuringProject/ID'),
        'vorrechnung': _t(se, 'InvoiceReferencedDocument/IssuerAssignedID'),
        'zeitraum': (_cii_datum(se, 'BillingSpecifiedPeriod/StartDateTime/DateTimeString'),
                     _cii_datum(se, 'BillingSpecifiedPeriod/EndDateTime/DateTimeString')),
        'lieferdatum': _cii_datum(de, 'ActualDeliverySupplyChainEvent/OccurrenceDateTime/DateTimeString'),
        'notizen': [n.text.strip() for n in _all(doc, 'IncludedNote/Content') if n.text and n.text.strip()],
        'verkaeufer': _partei_cii(ag.find('SellerTradeParty') if ag is not None else None),
        'kaeufer': _partei_cii(ag.find('BuyerTradeParty') if ag is not None else None),
        'zahlungsbedingungen': ' '.join(zb),
        'zahlungen': [],
        'positionen': [],
        'zu_abschlaege': [],
        'steuern': [],
        'summen': {
            'positionen': _t(ms, 'LineTotalAmount'), 'abschlaege': _t(ms, 'AllowanceTotalAmount'),
            'zuschlaege': _t(ms, 'ChargeTotalAmount'), 'netto': _t(ms, 'TaxBasisTotalAmount'),
            'steuer': steuer, 'brutto': _t(ms, 'GrandTotalAmount'), 'bezahlt': _t(ms, 'TotalPrepaidAmount'),
            'rundung': _t(ms, 'RoundingAmount'), 'zahlbar': _t(ms, 'DuePayableAmount'),
        },
        'anlagen': [],
    }
    for pm in _all(se, 'SpecifiedTradeSettlementPaymentMeans'):
        rech['zahlungen'].append({
            'art': _t(pm, 'TypeCode'), 'art_text': _t(pm, 'Information'),
            'verwendungszweck': _t(se, 'PaymentReference'),
            'iban': _t(pm, 'PayeePartyCreditorFinancialAccount/IBANID') or
                    _t(pm, 'PayeePartyCreditorFinancialAccount/ProprietaryID'),
            'inhaber': _t(pm, 'PayeePartyCreditorFinancialAccount/AccountName'),
            'bic': _t(pm, 'PayeeSpecifiedCreditorFinancialInstitution/BICID'),
            'mandat': next((_t(pt, 'DirectDebitMandateID') for pt in _all(se, 'SpecifiedTradePaymentTerms')
                            if _t(pt, 'DirectDebitMandateID')), ''),
            'lastschrift_konto': _t(pm, 'PayerPartyDebtorFinancialAccount/IBANID'),
            'karte': _t(pm, 'ApplicableTradeSettlementFinancialCard/ID'),
        })
    for ac in _all(se, 'SpecifiedTradeAllowanceCharge'):
        rech['zu_abschlaege'].append({
            'zuschlag': _t(ac, 'ChargeIndicator/Indicator').lower() == 'true',
            'grund': _t(ac, 'Reason') or _t(ac, 'ReasonCode'),
            'betrag': _t(ac, 'ActualAmount'),
            'satz': _t(ac, 'CategoryTradeTax/RateApplicablePercent'),
        })
    for tt in _all(se, 'ApplicableTradeTax'):
        rech['steuern'].append({
            'basis': _t(tt, 'BasisAmount'), 'betrag': _t(tt, 'CalculatedAmount'),
            'kat': _t(tt, 'CategoryCode'), 'satz': _t(tt, 'RateApplicablePercent'),
            'grund': _t(tt, 'ExemptionReason'),
        })
    for li in _all(tx, 'IncludedSupplyChainTradeLineItem'):
        la = li.find('SpecifiedLineTradeAgreement')
        ld = li.find('SpecifiedLineTradeDelivery')
        ls = li.find('SpecifiedLineTradeSettlement')
        rech['positionen'].append({
            'nr': _t(li, 'AssociatedDocumentLineDocument/LineID'),
            'name': _t(li, 'SpecifiedTradeProduct/Name'),
            'beschreibung': _t(li, 'SpecifiedTradeProduct/Description'),
            'artikelnr': _t(li, 'SpecifiedTradeProduct/SellerAssignedID'),
            'menge': _t(ld, 'BilledQuantity'),
            'einheit': _a(ld, 'BilledQuantity', 'unitCode'),
            'preis': _t(la, 'NetPriceProductTradePrice/ChargeAmount'),
            'preis_basis': _t(la, 'NetPriceProductTradePrice/BasisQuantity'),
            'netto': _t(ls, 'SpecifiedTradeSettlementLineMonetarySummation/LineTotalAmount'),
            'satz': _t(ls, 'ApplicableTradeTax/RateApplicablePercent'),
            'kat': _t(ls, 'ApplicableTradeTax/CategoryCode'),
            'zeitraum': (_cii_datum(ls, 'BillingSpecifiedPeriod/StartDateTime/DateTimeString'),
                         _cii_datum(ls, 'BillingSpecifiedPeriod/EndDateTime/DateTimeString')),
            'notiz': _t(li, 'AssociatedDocumentLineDocument/IncludedNote/Content'),
            'merkmale': [(_t(c, 'Description'), _t(c, 'Value'))
                         for c in _all(li, 'SpecifiedTradeProduct/ApplicableProductCharacteristic')],
        })
    for d in _all(ag, 'AdditionalReferencedDocument'):
        obj = d.find('AttachmentBinaryObject')
        rech['anlagen'].append({
            'id': _t(d, 'IssuerAssignedID'), 'beschreibung': _t(d, 'Name'),
            'datei': (obj.get('filename') if obj is not None else '') or '',
            'mime': (obj.get('mimeCode') if obj is not None else '') or '',
            'daten': (obj.text or '').strip() if obj is not None else '',
            'url': _t(d, 'URIID'),
        })
    return rech


def parse(data):
    root = _parse_xml(data)
    if root.tag in UBL_ROOTS:
        return _parse_ubl(root)
    if root.tag == CII_ROOT:
        return _parse_cii(root)
    raise KeineERechnung('Die Datei ist keine E-Rechnung (XRechnung/ZUGFeRD).')


# --------------------------------------------------------------- Ausgabe ----

def _zahl(s, stellen=2):
    s = (s or '').strip()
    if not s:
        return ''
    try:
        v = float(s)
    except ValueError:
        return s
    if stellen is None:
        txt = ('%.4f' % v).rstrip('0').rstrip('.')
        if '.' in txt:
            ganz, nach = txt.split('.')
        else:
            ganz, nach = txt, ''
    else:
        txt = f'{v:.{stellen}f}'
        ganz, nach = txt.split('.') if '.' in txt else (txt, '')
    neg = ganz.startswith('-')
    ganz = ganz.lstrip('-')
    gr = ''
    while len(ganz) > 3:
        gr = '.' + ganz[-3:] + gr
        ganz = ganz[:-3]
    res = ('-' if neg else '') + ganz + gr
    return res + (',' + nach if nach else '')


def _geld(s, w):
    z = _zahl(s, 2)
    if not z:
        return ''
    return f'{z} {"€" if w == "EUR" else w}'


def _e(s):
    return html.escape(s or '', quote=True)


def _iban(s):
    s = (s or '').replace(' ', '')
    return ' '.join(s[i:i + 4] for i in range(0, len(s), 4))


def _adresse(p):
    if not p:
        return ''
    zeilen = []
    if p.get('name'):
        zeilen.append(f'<b>{_e(p["name"])}</b>')
    if p.get('handelsname') and p.get('handelsname') != p.get('name'):
        zeilen.append(_e(p['handelsname']))
    if p.get('kontakt'):
        zeilen.append(_e(p['kontakt']))
    if p.get('strasse'):
        zeilen.append(_e(p['strasse']))
    if p.get('zusatz'):
        zeilen.append(_e(p['zusatz']))
    ort = ' '.join(x for x in (p.get('plz'), p.get('ort')) if x)
    if ort:
        zeilen.append(_e(ort))
    if p.get('land') and p.get('land') != 'DE':
        zeilen.append(_e(LAENDER.get(p['land'], p['land'])))
    return '<br>'.join(zeilen)


def _kontakt(p):
    teile = []
    if p.get('telefon'):
        teile.append('Tel. ' + _e(p['telefon']))
    if p.get('email'):
        teile.append(_e(p['email']))
    if p.get('ustid'):
        teile.append('USt-IdNr. ' + _e(p['ustid']))
    if p.get('steuernr'):
        teile.append('Steuernr. ' + _e(p['steuernr']))
    if p.get('register'):
        teile.append('Reg.-Nr. ' + _e(p['register']))
    return '<br>'.join(teile)


def titel(rech):
    t = TYPCODES.get(rech.get('typ', ''), 'Rechnung')
    return f'{t} {rech.get("nummer", "")}'.strip()


def to_html(rech, quelle=''):
    w = rech.get('waehrung') or 'EUR'
    blau = '#1D4ED8'
    grau = '#5B6678'
    v, k = rech.get('verkaeufer') or {}, rech.get('kaeufer') or {}
    h = []
    h.append('<html><head><meta charset="utf-8"></head>'
             '<body style="font-family: \'Segoe UI\', Arial, sans-serif; font-size: 9.5pt; color: #0F1B2D;">')
    # Kopf
    h.append(f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
             f'<td valign="top" width="55%"><span style="font-size: 8pt; color: {grau};">Rechnungssteller</span><br>'
             f'{_adresse(v)}<br><span style="font-size: 8pt; color: {grau};">{_kontakt(v)}</span></td>'
             f'<td valign="top" width="45%" align="right">'
             f'<span style="font-size: 18pt; font-weight: 700; color: {blau};">'
             f'{_e(TYPCODES.get(rech.get("typ", ""), "Rechnung"))}</span><br>'
             f'<span style="font-size: 11pt; font-weight: 600;">Nr. {_e(rech.get("nummer"))}</span></td>'
             f'</tr></table>')
    h.append('<p></p>')
    # Empfänger + Eckdaten
    eck = [('Rechnungsdatum', rech.get('datum')), ('Fällig am', rech.get('faellig')),
           ('Leistungsdatum', rech.get('lieferdatum'))]
    z0, z1 = rech.get('zeitraum') or ('', '')
    if z0 or z1:
        eck.append(('Leistungszeitraum', f'{z0} – {z1}'.strip(' –')))
    lw = rech.get('leitweg') or ''
    eck += [('Leitweg-ID' if re.match(r'^\d{2,12}(-[0-9A-Za-z]{1,30})?-\d{2}$', lw) else 'Käuferreferenz', lw),
            ('Bestellnummer', rech.get('bestellung')),
            ('Vertrag', rech.get('vertrag')), ('Projekt', rech.get('projekt')),
            ('Bezug auf Rechnung', rech.get('vorrechnung'))]
    eck_html = ''.join(f'<tr><td style="color: {grau}; padding-right: 10px; white-space: nowrap;">{_e(a)}</td>'
                       f'<td align="right" style="white-space: nowrap;"><b>{_e(b)}</b></td></tr>' for a, b in eck if b)
    h.append(f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
             f'<td valign="top" width="50%"><span style="font-size: 8pt; color: {grau};">Rechnungsempfänger</span><br>'
             f'{_adresse(k)}<br><span style="font-size: 8pt; color: {grau};">{_kontakt(k)}</span></td>'
             f'<td valign="top" width="50%" align="right"><table cellspacing="0" cellpadding="1">{eck_html}</table></td>'
             f'</tr></table>')
    h.append('<p></p>')
    # Positionen
    h.append(f'<table width="100%" cellspacing="0" cellpadding="4" style="border-collapse: collapse;">'
             f'<tr style="background-color: #EEF3FF;">'
             f'<th align="left" width="6%" style="white-space: nowrap;">Pos.</th><th align="left" width="40%">Bezeichnung</th>'
             f'<th align="right" width="12%" style="white-space: nowrap;">Menge</th>'
             f'<th align="right" width="16%" style="white-space: nowrap;">Einzelpreis</th>'
             f'<th align="right" width="9%" style="white-space: nowrap;">USt.</th>'
             f'<th align="right" width="17%" style="white-space: nowrap;">Netto</th></tr>')
    for i, p in enumerate(rech.get('positionen') or []):
        bez = f'<b>{_e(p.get("name"))}</b>'
        extra = []
        nr = (p.get('nr') or '').strip()
        if nr and nr != str(i + 1) and not nr.isdigit():
            extra.append('Position ' + _e(nr))
        if p.get('artikelnr'):
            extra.append('Art.-Nr. ' + _e(p['artikelnr']))
        if p.get('beschreibung') and p.get('beschreibung') != p.get('name'):
            extra.append(_e(p['beschreibung']))
        for mn, mw in p.get('merkmale') or []:
            if mn or mw:
                extra.append(f'{_e(mn)}: {_e(mw)}')
        pz0, pz1 = p.get('zeitraum') or ('', '')
        if pz0 or pz1:
            extra.append('Zeitraum ' + _e(f'{pz0} – {pz1}'.strip(' –')))
        if p.get('notiz'):
            extra.append(_e(p['notiz']))
        if extra:
            bez += f'<br><span style="font-size: 8pt; color: {grau};">' + '<br>'.join(extra) + '</span>'
        einheit = EINHEITEN.get(p.get('einheit', ''), p.get('einheit', ''))
        menge = ' '.join(x for x in (_zahl(p.get('menge'), None), _e(einheit)) if x)
        preis = _geld(p.get('preis'), w)
        if p.get('preis_basis') and _zahl(p.get('preis_basis'), None) not in ('', '1'):
            preis += f'<br><span style="font-size: 8pt; color: {grau};">je {_zahl(p["preis_basis"], None)}</span>'
        satz = (_zahl(p.get('satz'), None) + ' %') if p.get('satz') else ''
        bg = ' style="background-color: #FAFBFE;"' if i % 2 else ''
        pnr = nr if nr.isdigit() else str(i + 1)
        h.append(f'<tr{bg}><td valign="top">{_e(pnr)}</td><td valign="top">{bez}</td>'
                 f'<td valign="top" align="right" style="white-space: nowrap;">{menge}</td>'
                 f'<td valign="top" align="right" style="white-space: nowrap;">{preis}</td>'
                 f'<td valign="top" align="right" style="white-space: nowrap;">{satz}</td>'
                 f'<td valign="top" align="right" style="white-space: nowrap;">{_geld(p.get("netto"), w)}</td></tr>')
    h.append('</table>')
    # Zu- und Abschläge auf Belegebene
    za = rech.get('zu_abschlaege') or []
    # Summen
    s = rech.get('summen') or {}
    zeilen = [('Summe Positionen', s.get('positionen'), False)]
    for x in za:
        if _zahl(x.get('betrag')) in ('', '0,00', '-0,00'):
            continue
        label = ('Zuschlag' if x['zuschlag'] else 'Abschlag') + (f': {x["grund"]}' if x.get('grund') else '')
        betrag = x.get('betrag') or ''
        if betrag and not x['zuschlag'] and not betrag.startswith('-'):
            betrag = '-' + betrag
        zeilen.append((label, betrag, False))
    zeilen.append(('Gesamt netto', s.get('netto'), False))
    for st in rech.get('steuern') or []:
        kat = st.get('kat', '')
        satz = _zahl(st.get('satz'), None)
        txt = f'USt. {satz} %' if satz else 'USt.'
        if kat and kat != 'S':
            txt += f' ({STEUERKAT.get(kat, kat)})'
        txt += f' auf {_geld(st.get("basis"), w)}'
        zeilen.append((txt, st.get('betrag'), False))
    zeilen.append(('Gesamt brutto', s.get('brutto'), True))
    if s.get('bezahlt') and _zahl(s['bezahlt']) not in ('0,00', ''):
        zeilen.append(('Bereits bezahlt', '-' + s['bezahlt'].lstrip('-'), False))
    if s.get('rundung') and _zahl(s['rundung']) not in ('0,00', ''):
        zeilen.append(('Rundung', s['rundung'], False))
    zeilen.append(('Zahlbetrag', s.get('zahlbar'), True))
    summen = ''.join(
        f'<tr><td align="right" style="padding-right: 14px;{" font-weight: 700;" if fett else " color: " + grau + ";"}">'
        f'{_e(a)}</td><td align="right"{" style=\"font-weight: 700;\"" if fett else ""}>{_geld(b, w)}</td></tr>'
        for a, b, fett in zeilen if b)
    h.append('<p></p>')
    h.append(f'<table width="100%" cellspacing="0" cellpadding="0"><tr><td width="40%"></td><td width="60%" align="right">'
             f'<table cellspacing="0" cellpadding="2">{summen}</table></td></tr></table>')
    # Steuerbefreiungen
    gruende = [st['grund'] for st in rech.get('steuern') or [] if st.get('grund')]
    if gruende:
        h.append(f'<p style="font-size: 8.5pt;">{"<br>".join(_e(g) for g in gruende)}</p>')
    # Zahlung
    zz = []
    for z in rech.get('zahlungen') or []:
        art = z.get('art_text') or ZAHLARTEN.get(z.get('art', ''), '')
        teile = []
        if art:
            teile.append(f'<b>{_e(art)}</b>')
        if z.get('iban'):
            teile.append('IBAN ' + _e(_iban(z['iban'])))
        if z.get('bic'):
            teile.append('BIC ' + _e(z['bic']))
        if z.get('inhaber'):
            teile.append('Kontoinhaber ' + _e(z['inhaber']))
        if z.get('verwendungszweck'):
            teile.append('Verwendungszweck ' + _e(z['verwendungszweck']))
        if z.get('mandat'):
            teile.append('Mandatsreferenz ' + _e(z['mandat']))
        if z.get('lastschrift_konto'):
            teile.append('Belastetes Konto ' + _e(_iban(z['lastschrift_konto'])))
        if z.get('karte'):
            teile.append('Karte ' + _e(z['karte']))
        if teile:
            zz.append(' · '.join(teile))
    if rech.get('zahlungsbedingungen'):
        zz.append(_e(rech['zahlungsbedingungen']))
    if zz:
        h.append(f'<p></p><table width="100%" cellspacing="0" cellpadding="8" style="background-color: #F5F8FF;">'
                 f'<tr><td><span style="color: {blau}; font-weight: 700;">Zahlung</span><br>{"<br>".join(zz)}</td></tr></table>')
    # Hinweise
    if rech.get('notizen'):
        notes = [re.sub(r'^#[A-Z]{3}#', '', n).strip() for n in rech['notizen']]
        h.append(f'<p style="margin-top: 10px;"><span style="color: {grau};">Hinweise</span><br>'
                 + '<br>'.join(_e(n).replace('\n', '<br>') for n in notes if n) + '</p>')
    # Anlagen
    anl = rech.get('anlagen') or []
    if anl:
        li = []
        for a in anl:
            name = a.get('datei') or a.get('id') or 'Anlage'
            txt = _e(name)
            if a.get('beschreibung'):
                txt += ' – ' + _e(a['beschreibung'])
            if a.get('url'):
                txt += ' – ' + _e(a['url'])
            if a.get('daten'):
                ist_pdf = (a.get('mime') or '').lower() == 'application/pdf' or name.lower().endswith('.pdf')
                txt += ' (folgt auf den nächsten Seiten)' if ist_pdf else ' (in der E-Rechnung enthalten)'
            li.append(txt)
        h.append(f'<p><span style="color: {grau};">Anlagen</span><br>' + '<br>'.join(li) + '</p>')
    # Fuß
    syntax = 'XRechnung/EN 16931, UBL' if rech.get('syntax') == 'UBL' else 'XRechnung/ZUGFeRD, UN/CEFACT CII'
    h.append(f'<p style="font-size: 7.5pt; color: {grau}; margin-top: 14px;">Lesbare Darstellung einer elektronischen '
             f'Rechnung ({syntax}){" – Datei: " + _e(quelle) if quelle else ""}. Erstellt mit PrintPilot Mail. '
             f'Rechtlich maßgeblich ist die XML-Datei.</p>')
    h.append('</body></html>')
    return ''.join(h)


def anlagen_pdfs(rech):
    """Eingebettete PDF-Anlagen als Liste (dateiname, bytes)."""
    import base64
    out = []
    for a in rech.get('anlagen') or []:
        if not a.get('daten'):
            continue
        if (a.get('mime') or '').lower() != 'application/pdf' and not (a.get('datei') or '').lower().endswith('.pdf'):
            continue
        try:
            out.append((a.get('datei') or (a.get('id') or 'anlage') + '.pdf', base64.b64decode(a['daten'])))
        except Exception:
            pass
    return out


def als_pdf(xml_daten, pdf_pfad, quelle='', mit_anlagen=True):
    """Erzeugt eine lesbare PDF (A4) aus einer E-Rechnung. Braucht eine laufende QGuiApplication.
    Eingebettete PDF-Anlagen werden auf Wunsch hinten angehängt. Gibt die Seitenzahl zurück."""
    from PySide6.QtCore import QMarginsF, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument
    rech = parse(xml_daten)
    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setHtml(to_html(rech, quelle))
    tmp = pdf_pfad + '.tmp'
    w = QPdfWriter(tmp)
    w.setTitle(titel(rech))
    w.setCreator('PrintPilot Mail')
    w.setResolution(300)
    w.setPageLayout(QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait,
                                QMarginsF(14, 10, 12, 12), QPageLayout.Millimeter))
    doc.print_(w)
    del w
    anl = anlagen_pdfs(rech) if mit_anlagen else []
    import os
    import pypdfium2 as pdfium
    if anl:
        haupt = pdfium.PdfDocument(tmp)
        try:
            for _name, daten in anl:
                try:
                    a = pdfium.PdfDocument(daten)
                    try:
                        haupt.import_pages(a)
                    finally:
                        a.close()
                except Exception:
                    pass
            haupt.save(tmp + '2')
        finally:
            haupt.close()
        os.replace(tmp + '2', tmp)
    os.replace(tmp, pdf_pfad)
    pdf = pdfium.PdfDocument(pdf_pfad)
    try:
        return len(pdf)
    finally:
        pdf.close()
