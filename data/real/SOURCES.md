# Sources of the real data

The project has no physical sensors. All real data comes from the public sources below, consulted on 29 December 2026.

| File or value | Source | Licence | Changes made |
| --- | --- | --- | --- |
| `air_quality.csv` | Copernicus Atmosphere Monitoring Service (CAMS), European air quality forecast, through the [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api), variable `pm2_5` | [CC BY 4.0](https://open-meteo.com/en/licence) | None. Last 60 days kept |
| `daylight.csv` | [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs), variable `is_day` | [CC BY 4.0](https://open-meteo.com/en/licence) | None. Last 60 days kept |
| `routes.csv` | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; routes computed by [OSRM](https://project-osrm.org) | ODbL | Five points kept per route |
| District centres (`src/generate_data.py`) | OpenStreetMap relations [7150109](https://www.openstreetmap.org/relation/7150109) (Sousse Medina), [7150107](https://www.openstreetmap.org/relation/7150107) (Sousse Jawhara), [7150108](https://www.openstreetmap.org/relation/7150108) (Sousse Riadh), [7150106](https://www.openstreetmap.org/relation/7150106) (Sidi Abdelhamid), [7150105](https://www.openstreetmap.org/relation/7150105) (Hammam Sousse), [7150747](https://www.openstreetmap.org/relation/7150747) (Akouda) | ODbL | Rounded to 4 decimals |
| Electricity in Tunisia, 2025: 560.29 g CO2e/kWh | Ember (2026), with major processing by Our World in Data, ["Lifecycle carbon intensity of electricity generation"](https://ourworldindata.org/grapher/carbon-intensity-electricity) | CC BY 4.0 | None |
| Average petrol car 207.51 and hybrid car 162.76 g CO2e/km; electric car 0.20358 kWh/km | UK Department for Energy Security and Net Zero, [Greenhouse gas reporting: conversion factors 2026](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026) | Open Government Licence v3.0 | Driving and fuel production added together |
| Hydrogen from natural gas: 10 to 12 kg CO2e/kg | IEA (2024), [Global Hydrogen Review 2024](https://www.iea.org/reports/global-hydrogen-review-2024/ghg-emissions-of-hydrogen-and-its-derivatives) | CC BY 4.0 | Middle value: 11 |
| Hydrogen car: 0.79 to 0.89 kg/100 km | Toyota (2023), [Mirai technical specification](https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf) | Manufacturer document, value cited | Middle value: 0.84 |
| PM2.5 daily limit: 15 µg/m³ | WHO (2021), [Global air quality guidelines](https://www.who.int/publications/i/item/9789240034228) | Value cited | None |

Everything else is simulated by `src/generate_data.py`.
