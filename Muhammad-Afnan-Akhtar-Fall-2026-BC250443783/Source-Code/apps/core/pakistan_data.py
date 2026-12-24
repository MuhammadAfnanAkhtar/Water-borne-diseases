"""Pure reference data for the Pakistan demo (no Django imports).

All populations are rounded approximations; all facilities carry GENERIC names (no real hospital
names are used) and every number generated from this data is synthetic.
"""

PROVINCES = [
    ("PB", "Punjab"),
    ("SD", "Sindh"),
    ("KP", "Khyber Pakhtunkhwa"),
    ("BA", "Balochistan"),
    ("IC", "Islamabad Capital Territory"),
    ("AJ", "Azad Jammu & Kashmir"),
    ("GB", "Gilgit-Baltistan"),
]

# code, name, province, population, lat, lon, facilities[(type, name)]
_D = [
    ("PB-LHE", "Lahore", "PB", 13004000, 31.52, 74.36, [("DHQ", "DHQ Hospital Lahore"), ("THQ", "THQ Hospital Raiwind"), ("RHC", "RHC Ferozewala")]),
    ("PB-RWP", "Rawalpindi", "PB", 5400000, 33.60, 73.04, [("DHQ", "DHQ Hospital Rawalpindi"), ("THQ", "THQ Hospital Murree"), ("THQ", "THQ Hospital Gujar Khan")]),
    ("PB-FSD", "Faisalabad", "PB", 9075000, 31.42, 73.08, [("DHQ", "DHQ Hospital Faisalabad"), ("THQ", "THQ Hospital Samundri"), ("RHC", "RHC Chak Jhumra")]),
    ("PB-MUX", "Multan", "PB", 4745000, 30.20, 71.47, [("DHQ", "DHQ Hospital Multan"), ("THQ", "THQ Hospital Shujabad"), ("RHC", "RHC Jalalpur Pirwala")]),
    ("PB-GRW", "Gujranwala", "PB", 5014000, 32.16, 74.19, [("DHQ", "DHQ Hospital Gujranwala"), ("THQ", "THQ Hospital Wazirabad"), ("RHC", "RHC Kamoke")]),
    ("PB-BWP", "Bahawalpur", "PB", 3669000, 29.40, 71.68, [("DHQ", "DHQ Hospital Bahawalpur"), ("THQ", "THQ Hospital Hasilpur")]),
    ("PB-SGD", "Sargodha", "PB", 4334000, 32.08, 72.67, [("DHQ", "DHQ Hospital Sargodha"), ("THQ", "THQ Hospital Shahpur"), ("RHC", "RHC Sillanwali")]),
    ("PB-DGK", "D.G. Khan", "PB", 3400000, 30.05, 70.64, [("DHQ", "DHQ Hospital D.G. Khan"), ("THQ", "THQ Hospital Taunsa"), ("RHC", "RHC Kot Chutta")]),
    ("SD-KHI", "Karachi", "SD", 20382000, 24.86, 67.01, [("DHQ", "District Hospital Karachi East"), ("THQ", "THQ Hospital Gadap"), ("RHC", "RHC Bin Qasim")]),
    ("SD-HYD", "Hyderabad", "SD", 2200000, 25.39, 68.37, [("DHQ", "District Hospital Hyderabad"), ("THQ", "THQ Hospital Latifabad"), ("RHC", "RHC Hatri")]),
    ("SD-SKR", "Sukkur", "SD", 1640000, 27.70, 68.86, [("DHQ", "DHQ Hospital Sukkur"), ("THQ", "THQ Hospital Rohri"), ("RHC", "RHC Pano Aqil")]),
    ("SD-LRK", "Larkana", "SD", 1740000, 27.56, 68.21, [("DHQ", "DHQ Hospital Larkana"), ("THQ", "THQ Hospital Dokri"), ("RHC", "RHC Ratodero")]),
    ("SD-DDU", "Dadu", "SD", 1550000, 26.73, 67.78, [("DHQ", "DHQ Hospital Dadu"), ("THQ", "THQ Hospital Mehar"), ("RHC", "RHC Johi")]),
    ("SD-THR", "Tharparkar", "SD", 1780000, 24.74, 69.80, [("DHQ", "DHQ Hospital Mithi"), ("THQ", "THQ Hospital Diplo"), ("BHU", "BHU Chachro")]),
    ("SD-MPK", "Mirpurkhas", "SD", 1550000, 25.53, 69.01, [("DHQ", "DHQ Hospital Mirpurkhas"), ("THQ", "THQ Hospital Digri")]),
    ("KP-PEW", "Peshawar", "KP", 4750000, 34.01, 71.52, [("DHQ", "District Hospital Peshawar"), ("THQ", "THQ Hospital Badaber"), ("RHC", "RHC Shahi Katta")]),
    ("KP-SWT", "Swat", "KP", 2687000, 34.77, 72.36, [("DHQ", "DHQ Hospital Saidu"), ("THQ", "THQ Hospital Matta"), ("RHC", "RHC Kabal")]),
    ("KP-ATD", "Abbottabad", "KP", 1332000, 34.15, 73.21, [("DHQ", "DHQ Hospital Abbottabad"), ("THQ", "THQ Hospital Havelian")]),
    ("KP-BNU", "Bannu", "KP", 1167000, 32.99, 70.60, [("DHQ", "DHQ Hospital Bannu"), ("THQ", "THQ Hospital Domel"), ("RHC", "RHC Miryan")]),
    ("KP-DIK", "D.I. Khan", "KP", 1627000, 31.83, 70.90, [("DHQ", "DHQ Hospital D.I. Khan"), ("THQ", "THQ Hospital Paharpur"), ("RHC", "RHC Kulachi")]),
    ("KP-KHT", "Kohat", "KP", 1100000, 33.59, 71.44, [("DHQ", "DHQ Hospital Kohat"), ("THQ", "THQ Hospital Lachi")]),
    ("KP-MDN", "Mardan", "KP", 2373000, 34.20, 72.04, [("DHQ", "DHQ Hospital Mardan"), ("THQ", "THQ Hospital Takht Bhai"), ("RHC", "RHC Rustam")]),
    ("BA-QTA", "Quetta", "BA", 2275000, 30.18, 67.00, [("DHQ", "DHQ Hospital Quetta"), ("THQ", "THQ Hospital Hanna"), ("RHC", "RHC Kuchlak")]),
    ("BA-KEC", "Turbat (Kech)", "BA", 1000000, 26.00, 63.05, [("DHQ", "DHQ Hospital Turbat"), ("THQ", "THQ Hospital Tump"), ("RHC", "RHC Hoshab")]),
    ("BA-GWD", "Gwadar", "BA", 360000, 25.12, 62.32, [("DHQ", "DHQ Hospital Gwadar"), ("THQ", "THQ Hospital Pasni")]),
    ("BA-KHZ", "Khuzdar", "BA", 800000, 27.81, 66.61, [("DHQ", "DHQ Hospital Khuzdar"), ("THQ", "THQ Hospital Nal"), ("RHC", "RHC Zehri")]),
    ("BA-ZHB", "Zhob", "BA", 310000, 31.34, 69.45, [("DHQ", "DHQ Hospital Zhob"), ("BHU", "BHU Qamar Din Karez")]),
    ("BA-NSR", "Naseerabad", "BA", 570000, 28.55, 68.22, [("DHQ", "DHQ Hospital Dera Murad Jamali"), ("THQ", "THQ Hospital Tamboo")]),
    ("IC-ISB", "Islamabad", "IC", 2364000, 33.68, 73.05, [("DHQ", "DHQ Hospital Islamabad"), ("RHC", "RHC Tarlai"), ("RHC", "RHC Bhara Kahu")]),
    ("AJ-MZG", "Muzaffarabad", "AJ", 650000, 34.37, 73.47, [("DHQ", "DHQ Hospital Muzaffarabad"), ("RHC", "RHC Pattika")]),
    ("AJ-MPR", "Mirpur", "AJ", 456000, 33.15, 73.75, [("DHQ", "DHQ Hospital Mirpur"), ("THQ", "THQ Hospital Dadyal")]),
    ("GB-GIL", "Gilgit", "GB", 330000, 35.92, 74.31, [("DHQ", "DHQ Hospital Gilgit"), ("RHC", "RHC Danyore")]),
    ("GB-SKD", "Skardu", "GB", 290000, 35.30, 75.63, [("DHQ", "DHQ Hospital Skardu"), ("THQ", "THQ Hospital Khaplu")]),
]

_SHARES = {2: (0.62, 0.38), 3: (0.50, 0.30, 0.20)}

DISTRICTS = []
FACILITIES = []
for _code, _name, _prov, _pop, _lat, _lon, _facs in _D:
    DISTRICTS.append({"code": _code, "name": _name, "province": _prov, "population": _pop, "latitude": _lat, "longitude": _lon})
    for _i, (_ftype, _fname) in enumerate(_facs, start=1):
        FACILITIES.append({
            "code": f"{_code}-{_i:02d}", "name": _fname, "facility_type": _ftype, "district": _code,
            "province": _prov, "share": _SHARES[len(_facs)][_i - 1],
        })

# code, name, category (Disease.Category values), description
DISEASES = [
    ("DENGUE", "Dengue Fever", "VECTOR", "Aedes-borne viral fever with post-monsoon peaks in Punjab, Sindh, KP and Islamabad."),
    ("MALARIA", "Malaria", "VECTOR", "Plasmodium vivax/falciparum infection, highest in Sindh, Balochistan and southern KP after floods and monsoon rains."),
    ("TYPHOID", "Typhoid (Enteric Fever)", "WATER", "Salmonella Typhi infection, including extensively drug-resistant (XDR) strains in Sindh and Punjab."),
    ("AWD", "Acute Watery Diarrhoea / Cholera", "WATER", "Acute watery diarrhoea with suspected cholera clusters during summer and flood displacement."),
    ("MEASLES", "Measles", "VPD", "Highly contagious vaccine-preventable disease with late-winter and spring peaks in under-immunised districts."),
    ("AFP", "Acute Flaccid Paralysis (Polio)", "VPD", "Sentinel syndrome for poliovirus detection; any cluster demands immediate investigation."),
    ("CCHF", "Crimean-Congo Haemorrhagic Fever", "ZOONOTIC", "Tick-borne zoonosis peaking around Eid-ul-Adha livestock movement, mainly Balochistan, KP and Punjab."),
    ("ILI", "Influenza-like Illness", "RESPIRATORY", "Syndromic indicator of seasonal influenza and other winter respiratory viruses."),
    ("HEPE", "Hepatitis E", "WATER", "Water-borne viral hepatitis linked to contaminated supplies during and after the monsoon."),
    ("CL", "Cutaneous Leishmaniasis", "VECTOR", "Sandfly-borne skin disease endemic in Balochistan and KP, reported mostly in cooler months."),
]

# Alert rules for the demo (demo defaults only - not official thresholds)
# name, disease, method (ABSOLUTE/PERCENT/MULTIPLIER), absolute, percent, multiplier, min_cases, baseline_n, severity
DEMO_RULES = [
    ("Dengue surge (+60%)", "DENGUE", "PERCENT", None, 60, None, 30, 4, "HIGH"),
    ("Dengue critical load (>=150/week)", "DENGUE", "ABSOLUTE", 150, None, None, 150, 4, "CRITICAL"),
    ("Malaria rise (+80%)", "MALARIA", "PERCENT", None, 80, None, 25, 4, "MEDIUM"),
    ("AWD / cholera rise (+60%)", "AWD", "PERCENT", None, 60, None, 40, 4, "HIGH"),
    ("Typhoid rise (+50%)", "TYPHOID", "PERCENT", None, 50, None, 25, 4, "MEDIUM"),
    ("Measles doubling", "MEASLES", "MULTIPLIER", None, None, 2.5, 10, 4, "HIGH"),
    ("AFP cluster (>=2 cases)", "AFP", "ABSOLUTE", 2, None, None, 2, 4, "HIGH"),
    ("CCHF cluster (>=3 cases)", "CCHF", "ABSOLUTE", 3, None, None, 3, 4, "HIGH"),
    ("ILI winter surge (+60%)", "ILI", "PERCENT", None, 60, None, 80, 4, "LOW"),
    ("Hepatitis E rise (+100%)", "HEPE", "PERCENT", None, 100, None, 10, 4, "MEDIUM"),
    ("Leishmaniasis rise (+100%)", "CL", "PERCENT", None, 100, None, 12, 4, "LOW"),
]

DEMO_USERS = [
    # username, first, last, role, district code, designation
    ("admin", "Sana", "Iqbal", "SUPER_ADMIN", None, "System Administrator, Disease Surveillance Unit"),
    ("central", "Imran", "Qureshi", "CENTRAL_ANALYST", None, "Senior Epidemiologist, National Surveillance Cell"),
    ("do_rawalpindi", "Ayesha", "Malik", "DISTRICT_OFFICER", "PB-RWP", "District Health Officer, Rawalpindi"),
    ("do_karachi", "Farhan", "Siddiqui", "DISTRICT_OFFICER", "SD-KHI", "District Health Officer, Karachi"),
    ("do_peshawar", "Gul", "Rehman", "DISTRICT_OFFICER", "KP-PEW", "District Health Officer, Peshawar"),
    ("do_quetta", "Nasreen", "Baloch", "DISTRICT_OFFICER", "BA-QTA", "District Health Officer, Quetta"),
    ("do_lahore", "Usman", "Cheema", "DISTRICT_OFFICER", "PB-LHE", "District Health Officer, Lahore"),
    ("rep_rawalpindi", "Bilal", "Hussain", "FACILITY_REPORTER", "PB-RWP", "Surveillance Focal Person"),
    ("rep_lahore", "Hira", "Anwar", "FACILITY_REPORTER", "PB-LHE", "Surveillance Focal Person"),
    ("rep_karachi", "Zeeshan", "Ahmed", "FACILITY_REPORTER", "SD-KHI", "Surveillance Focal Person"),
]
