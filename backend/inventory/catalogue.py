CATALOGUE = {
    '1/0.44': ('1.0', '5670', '13446', '24404', '32599', '5 A'),
    '3/0.29': ('1.55', '7083', '16911', '25878', '34026', '10 A'),
    '3/0.36': ('1.55', '10192', '25878', '37899', '50937', '15 A'),
    '7/0.29': ('2.5', '15333', '34229', '53243', '72260', '20 A'),
    '7/0.36': ('4.0', '21111', '48242', '76488', '102189', '28 A'),
    '7/0.44': ('6.0', '31222', '72012', '116101', '156701', '36 A'),
    '7/0.52': ('10.0', '51444', '109339', '171142', '228187', '43 A'),
    '7/0.64': ('16.0', '75778', '160049', '246526', '329603', '53 A'),
    '19/0.44': ('20', '101414', None, None, None, '60 A'),
}

CONSTRUCTION_PRICES = {
    'Bare Core': 0,
    '2 Core Flat': 1,
    '3 Core Round': 2,
    '4 Core Round': 3,
}


def get_catalogue_price(strand_notation, construction_type):
    row = CATALOGUE.get(strand_notation)
    if not row:
        return None
    price_index = CONSTRUCTION_PRICES.get(construction_type)
    if price_index is None:
        return None
    prices = row[1:5]
    return prices[price_index] if price_index < len(prices) else None
