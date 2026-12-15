"""Example responses shown in the OpenAPI documentation (/docs).

Captured from a real run of the platform (Dec 2026) and shortened to two items per list.
``ok(name)`` builds the ``responses`` entry of a route; see tests/test_openapi_docs.py.
"""

from __future__ import annotations

EXAMPLES: dict = {'health': {'status': 'ok',
            'database': {'status': 'up', 'latency_ms': 1.33},
            'ingestion_service': {'status': 'up', 'version': '1.0.0'},
            'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                      'age_hours': 0.5,
                                      'stale': False,
                                      'last_error': None,
                                      'last_error_at': None,
                                      'circuit_state': 'closed',
                                      'running': False,
                                      'next_scheduled_run': '2026-12-16T03:01:40.239015+00:00',
                                      'status': 'ok'},
                        'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                  'age_hours': 0.6,
                                  'stale': False,
                                  'last_error': 'wind_farms: icaen unreachable: ConnectError: [Errno 111] '
                                                'Connection refused; solar_plants: icaen unreachable: '
                                                'ConnectError: [Errno 111] Connection refused; '
                                                'self_consumption: icaen unreachable: ConnectError: [Errno '
                                                '111] Connection refused; production_register: circuit open: '
                                                'source temporarily disabled after repeated failures',
                                  'last_error_at': '2026-12-15T21:10:28.741082+00:00',
                                  'circuit_state': 'closed',
                                  'running': False,
                                  'next_scheduled_run': '2026-12-16T21:02:10.239015+00:00',
                                  'status': 'ok'}}},
 'counties': {'items': [{'code': '01',
                         'name': 'Alt Camp',
                         'capital': 'Valls',
                         'area_km2': 537.63,
                         'lat': 41.3281,
                         'lon': 1.3086},
                        {'code': '02',
                         'name': 'Alt Empordà',
                         'capital': 'Figueres',
                         'area_km2': 1356.64,
                         'lat': 42.3047,
                         'lon': 2.9537}]},
 'weather_ranking': {'items': [{'rank': 1, 'code': '18', 'name': 'Garrigues', 'value': 17.34},
                               {'rank': 2, 'code': '37', 'name': 'Terra Alta', 'value': 17.22}],
                     'pagination': {'page': 1, 'limit': 2, 'total': 43, 'pages': 22},
                     'meta': {'metric': 'solar',
                              'unit': 'Mean daily shortwave radiation (MJ/m²/day)',
                              'order': 'desc',
                              'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365}},
                     'data_quality': {'complete': True,
                                      'warnings': [],
                                      'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                                'age_hours': 0.5,
                                                                'stale': False,
                                                                'last_error': None,
                                                                'last_error_at': None}},
                                      'coverage': {'weather': {'expected_days': 365,
                                                               'available_from': '2025-12-15',
                                                               'available_to': '2026-12-14',
                                                               'counties_without_data': [],
                                                               'counties_below_90pct': [],
                                                               'complete': True}},
                                      'notes': ['Weather is sampled at one representative point per county '
                                                '(ERA5 reanalysis for the past, forecast model for the last '
                                                'days and the next week).',
                                                'River discharge comes from the GloFAS model (5 km grid); '
                                                'the county value is the largest flow among several sampling '
                                                'points, as a proxy for its main river.']}},
 'county_weather': {'county': {'code': '33', 'name': 'Segrià'},
                    'series': [{'period_start': '2025-12-01',
                                'days': 17,
                                'is_forecast': False,
                                'radiation_mj_m2': 5.07,
                                'sunshine_hours': 4.93,
                                'wind_mean_kmh': 6.52,
                                'wind_max_kmh': 22.6,
                                'precipitation_mm': 38.9,
                                'snowfall_cm': 0.28,
                                'river_discharge_m3s': 16.21},
                               {'period_start': '2026-01-01',
                                'days': 31,
                                'is_forecast': False,
                                'radiation_mj_m2': 6.57,
                                'sunshine_hours': 5.74,
                                'wind_mean_kmh': 10.25,
                                'wind_max_kmh': 41.7,
                                'precipitation_mm': 103.0,
                                'snowfall_cm': 0.91,
                                'river_discharge_m3s': 22.8}],
                    'meta': {'granularity': 'month',
                             'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365},
                             'units': {'radiation_mj_m2': 'MJ/m²/day',
                                       'sunshine_hours': 'h/day',
                                       'wind_mean_kmh': 'km/h',
                                       'wind_max_kmh': 'km/h',
                                       'precipitation_mm': 'mm',
                                       'snowfall_cm': 'cm',
                                       'river_discharge_m3s': 'm³/s'}},
                    'data_quality': {'complete': True,
                                     'warnings': [],
                                     'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                               'age_hours': 0.5,
                                                               'stale': False,
                                                               'last_error': None,
                                                               'last_error_at': None}},
                                     'coverage': {'weather': {'expected_days': 365,
                                                              'available_from': '2025-12-15',
                                                              'available_to': '2026-12-14',
                                                              'counties_without_data': [],
                                                              'counties_below_90pct': [],
                                                              'complete': True},
                                                  'river_discharge': {'expected_days': 365,
                                                                      'available_from': '2025-12-15',
                                                                      'available_to': '2026-12-14',
                                                                      'counties_without_data': [],
                                                                      'counties_below_90pct': [],
                                                                      'complete': True}},
                                     'notes': ['Weather is sampled at one representative point per county '
                                               '(ERA5 reanalysis for the past, forecast model for the last '
                                               'days and the next week).',
                                               'River discharge comes from the GloFAS model (5 km grid); the '
                                               'county value is the largest flow among several sampling '
                                               'points, as a proxy for its main river.']}},
 'potential_vs_installed': {'items': [{'code': '01',
                                       'name': 'Alt Camp',
                                       'potential': 0.7183,
                                       'installed_mw': 36.066,
                                       'density_mw_km2': 0.06708,
                                       'saturation': 0.1728,
                                       'opportunity': 0.5942},
                                      {'code': '02',
                                       'name': 'Alt Empordà',
                                       'potential': 0.4296,
                                       'installed_mw': 93.945,
                                       'density_mw_km2': 0.06925,
                                       'saturation': 0.1784,
                                       'opportunity': 0.353}],
                            'correlation': {'pearson_r': -0.033,
                                            'counties': 43,
                                            'interpretation': 'r = -0.033: no clear relation; installations '
                                                              'are not placed where the resource is best.'},
                            'meta': {'technology': 'solar',
                                     'period': {'date_from': '2025-12-15',
                                                'date_to': '2026-12-14',
                                                'days': 365},
                                     'metrics': {'potential': '0-1. Quality of the natural resource compared '
                                                              'with the other counties (1 = best in '
                                                              'Catalonia).',
                                                 'installed_mw': 'Megawatts already in service in the '
                                                                 'county.',
                                                 'density_mw_km2': 'Installed MW per km² of county area, so '
                                                                   'big and small counties are comparable.',
                                                 'saturation': '0-1. Installed density relative to the 90th '
                                                               'percentile of the counties with capacity (1 '
                                                               '= among the most crowded).',
                                                 'opportunity': '0-1. potential × (1 − saturation). High = '
                                                                'good resource and little built yet.',
                                                 'pipeline_mw': 'MW of projects still in process or '
                                                                'authorised but not yet in service.'}},
                            'data_quality': {'complete': True,
                                             'warnings': [],
                                             'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                                       'age_hours': 0.5,
                                                                       'stale': False,
                                                                       'last_error': None,
                                                                       'last_error_at': None},
                                                         'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                                                   'age_hours': 0.6,
                                                                   'stale': False,
                                                                   'last_error': 'wind_farms: icaen '
                                                                                 'unreachable: ConnectError: '
                                                                                 '[Errno 111] Connection '
                                                                                 'refused; solar_plants: '
                                                                                 'icaen unreachable: '
                                                                                 'ConnectError: [Errno 111] '
                                                                                 'Connection refused; '
                                                                                 'self_consumption: icaen '
                                                                                 'unreachable: ConnectError: '
                                                                                 '[Errno 111] Connection '
                                                                                 'refused; '
                                                                                 'production_register: '
                                                                                 'circuit open: source '
                                                                                 'temporarily disabled after '
                                                                                 'repeated failures',
                                                                   'last_error_at': '2026-12-15T21:10:28.741082+00:00'}},
                                             'coverage': {'weather': {'expected_days': 365,
                                                                      'available_from': '2025-12-15',
                                                                      'available_to': '2026-12-14',
                                                                      'counties_without_data': [],
                                                                      'counties_below_90pct': [],
                                                                      'complete': True},
                                                          'installations': {'production_register_last_year': 2023,
                                                                            'has_projects': True}},
                                             'notes': ['Weather is sampled at one representative point per '
                                                       'county (ERA5 reanalysis for the past, forecast model '
                                                       'for the last days and the next week).',
                                                       'River discharge comes from the GloFAS model (5 km '
                                                       'grid); the county value is the largest flow among '
                                                       'several sampling points, as a proxy for its main '
                                                       'river.']}},
 'opportunity_ranking': {'items': [{'rank': 1,
                                    'code': '18',
                                    'name': 'Garrigues',
                                    'score': 0.9438,
                                    'opportunity': {'solar': 0.9438,
                                                    'wind': 0.011,
                                                    'hydro': 0.0,
                                                    'all': 0.3183},
                                    'potential': {'solar': 1.0, 'wind': 0.4514, 'hydro': 0.0},
                                    'saturation': {'solar': 0.0562, 'wind': 0.9756, 'hydro': 0.0032},
                                    'installed_mw': {'solar': 17.381, 'wind': 182.3, 'hydro': 0.987}},
                                   {'rank': 2,
                                    'code': '37',
                                    'name': 'Terra Alta',
                                    'score': 0.8998,
                                    'opportunity': {'solar': 0.8998,
                                                    'wind': 0.0,
                                                    'hydro': 0.9978,
                                                    'all': 0.6325},
                                    'potential': {'solar': 0.9155, 'wind': 1.0, 'hydro': 0.9978},
                                    'saturation': {'solar': 0.0172, 'wind': 1.0, 'hydro': 0.0},
                                    'installed_mw': {'solar': 4.948, 'wind': 379.29, 'hydro': 0.0}}],
                         'pagination': {'page': 1, 'limit': 2, 'total': 43, 'pages': 22},
                         'meta': {'technology': 'solar',
                                  'min_score': 0.0,
                                  'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365},
                                  'metrics': {'potential': '0-1. Quality of the natural resource compared '
                                                           'with the other counties (1 = best in Catalonia).',
                                              'installed_mw': 'Megawatts already in service in the county.',
                                              'density_mw_km2': 'Installed MW per km² of county area, so big '
                                                                'and small counties are comparable.',
                                              'saturation': '0-1. Installed density relative to the 90th '
                                                            'percentile of the counties with capacity (1 = '
                                                            'among the most crowded).',
                                              'opportunity': '0-1. potential × (1 − saturation). High = good '
                                                             'resource and little built yet.',
                                              'pipeline_mw': 'MW of projects still in process or authorised '
                                                             'but not yet in service.'}},
                         'data_quality': {'complete': True,
                                          'warnings': [],
                                          'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                                    'age_hours': 0.5,
                                                                    'stale': False,
                                                                    'last_error': None,
                                                                    'last_error_at': None},
                                                      'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                                                'age_hours': 0.6,
                                                                'stale': False,
                                                                'last_error': 'wind_farms: icaen '
                                                                              'unreachable: ConnectError: '
                                                                              '[Errno 111] Connection '
                                                                              'refused; solar_plants: icaen '
                                                                              'unreachable: ConnectError: '
                                                                              '[Errno 111] Connection '
                                                                              'refused; self_consumption: '
                                                                              'icaen unreachable: '
                                                                              'ConnectError: [Errno 111] '
                                                                              'Connection refused; '
                                                                              'production_register: circuit '
                                                                              'open: source temporarily '
                                                                              'disabled after repeated '
                                                                              'failures',
                                                                'last_error_at': '2026-12-15T21:10:28.741082+00:00'}},
                                          'coverage': {'weather': {'expected_days': 365,
                                                                   'available_from': '2025-12-15',
                                                                   'available_to': '2026-12-14',
                                                                   'counties_without_data': [],
                                                                   'counties_below_90pct': [],
                                                                   'complete': True},
                                                       'river_discharge': {'expected_days': 365,
                                                                           'available_from': '2025-12-15',
                                                                           'available_to': '2026-12-14',
                                                                           'counties_without_data': [],
                                                                           'counties_below_90pct': [],
                                                                           'complete': True},
                                                       'installations': {'production_register_last_year': 2023,
                                                                         'has_projects': True}},
                                          'notes': ['Weather is sampled at one representative point per '
                                                    'county (ERA5 reanalysis for the past, forecast model '
                                                    'for the last days and the next week).',
                                                    'River discharge comes from the GloFAS model (5 km '
                                                    'grid); the county value is the largest flow among '
                                                    'several sampling points, as a proxy for its main '
                                                    'river.']}},
 'pipeline': {'items': [{'code': '30',
                         'name': "Ribera d'Ebre",
                         'potential': 0.2311,
                         'installed_mw': 45.03,
                         'pipeline_mw': 223.7,
                         'pipeline_projects': 4,
                         'pipeline_by_status': {'in_process': 223.7},
                         'growth_pct': 496.8,
                         'verdict': 'weak_resource'},
                        {'code': '18',
                         'name': 'Garrigues',
                         'potential': 0.4514,
                         'installed_mw': 182.3,
                         'pipeline_mw': 196.06,
                         'pipeline_projects': 4,
                         'pipeline_by_status': {'in_process': 196.06},
                         'growth_pct': 107.5,
                         'verdict': 'weak_resource'}],
              'summary': {'pipeline_mw': 1087.58,
                          'mw_weighted_potential': 0.438,
                          'pearson_r_potential_vs_pipeline': 0.584,
                          'interpretation': 'r = 0.584: a moderate positive relation; counties with a better '
                                            'resource tend to have more installed.'},
              'meta': {'technology': 'wind',
                       'statuses': ['in_process', 'authorised'],
                       'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365},
                       'metrics': {'potential': '0-1. Quality of the natural resource compared with the '
                                                'other counties (1 = best in Catalonia).',
                                   'installed_mw': 'Megawatts already in service in the county.',
                                   'density_mw_km2': 'Installed MW per km² of county area, so big and small '
                                                     'counties are comparable.',
                                   'saturation': '0-1. Installed density relative to the 90th percentile of '
                                                 'the counties with capacity (1 = among the most crowded).',
                                   'opportunity': '0-1. potential × (1 − saturation). High = good resource '
                                                  'and little built yet.',
                                   'pipeline_mw': 'MW of projects still in process or authorised but not yet '
                                                  'in service.'}},
              'data_quality': {'complete': True,
                               'warnings': [],
                               'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                         'age_hours': 0.5,
                                                         'stale': False,
                                                         'last_error': None,
                                                         'last_error_at': None},
                                           'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                                     'age_hours': 0.6,
                                                     'stale': False,
                                                     'last_error': 'wind_farms: icaen unreachable: '
                                                                   'ConnectError: [Errno 111] Connection '
                                                                   'refused; solar_plants: icaen '
                                                                   'unreachable: ConnectError: [Errno 111] '
                                                                   'Connection refused; self_consumption: '
                                                                   'icaen unreachable: ConnectError: [Errno '
                                                                   '111] Connection refused; '
                                                                   'production_register: circuit open: '
                                                                   'source temporarily disabled after '
                                                                   'repeated failures',
                                                     'last_error_at': '2026-12-15T21:10:28.741082+00:00'}},
                               'coverage': {'weather': {'expected_days': 365,
                                                        'available_from': '2025-12-15',
                                                        'available_to': '2026-12-14',
                                                        'counties_without_data': [],
                                                        'counties_below_90pct': [],
                                                        'complete': True},
                                            'installations': {'production_register_last_year': 2023,
                                                              'has_projects': True}},
                               'notes': ['Weather is sampled at one representative point per county (ERA5 '
                                         'reanalysis for the past, forecast model for the last days and the '
                                         'next week).',
                                         'River discharge comes from the GloFAS model (5 km grid); the '
                                         'county value is the largest flow among several sampling points, as '
                                         'a proxy for its main river.']}},
 'summary': {'technologies': {'solar': {'installed_mw': 3108.28,
                                        'best_opportunities': [{'code': '18',
                                                                'name': 'Garrigues',
                                                                'opportunity': 0.9438,
                                                                'potential': 1.0},
                                                               {'code': '37',
                                                                'name': 'Terra Alta',
                                                                'opportunity': 0.8998,
                                                                'potential': 0.9155}],
                                        'most_crowded': [{'code': '11',
                                                          'name': 'Baix Llobregat',
                                                          'saturation': 1.0,
                                                          'density_mw_km2': 0.58385},
                                                         {'code': '13',
                                                          'name': 'Barcelonès',
                                                          'saturation': 1.0,
                                                          'density_mw_km2': 1.18384}]},
                              'wind': {'installed_mw': 1376.07,
                                       'best_opportunities': [{'code': '02',
                                                               'name': 'Alt Empordà',
                                                               'opportunity': 0.5438,
                                                               'potential': 0.5438},
                                                              {'code': '10',
                                                               'name': 'Baix Empordà',
                                                               'opportunity': 0.4141,
                                                               'potential': 0.4141}],
                                       'most_crowded': [{'code': '16',
                                                         'name': 'Conca de Barberà',
                                                         'saturation': 1.0,
                                                         'density_mw_km2': 0.2344},
                                                        {'code': '37',
                                                         'name': 'Terra Alta',
                                                         'saturation': 1.0,
                                                         'density_mw_km2': 0.51072}]},
                              'hydro': {'installed_mw': 2355.06,
                                        'best_opportunities': [{'code': '22',
                                                                'name': 'Montsià',
                                                                'opportunity': 0.9987,
                                                                'potential': 1.0},
                                                               {'code': '37',
                                                                'name': 'Terra Alta',
                                                                'opportunity': 0.9978,
                                                                'potential': 0.9978}],
                                        'most_crowded': [{'code': '25',
                                                          'name': 'Pallars Jussà',
                                                          'saturation': 1.0,
                                                          'density_mw_km2': 0.49286},
                                                         {'code': '30',
                                                          'name': "Ribera d'Ebre",
                                                          'saturation': 1.0,
                                                          'density_mw_km2': 0.381}]}},
             'best_overall': [{'code': '37', 'name': 'Terra Alta', 'opportunity': 0.6325},
                              {'code': '22', 'name': 'Montsià', 'opportunity': 0.6134}],
             'catalonia_average': {'radiation_mj_m2_day': 16.8,
                                   'wind_power_density_w_m2': 17.02,
                                   'river_discharge_m3s': 33.0,
                                   'precipitation_mm_year': 835.01},
             'meta': {'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365},
                      'metrics': {'potential': '0-1. Quality of the natural resource compared with the other '
                                               'counties (1 = best in Catalonia).',
                                  'installed_mw': 'Megawatts already in service in the county.',
                                  'density_mw_km2': 'Installed MW per km² of county area, so big and small '
                                                    'counties are comparable.',
                                  'saturation': '0-1. Installed density relative to the 90th percentile of '
                                                'the counties with capacity (1 = among the most crowded).',
                                  'opportunity': '0-1. potential × (1 − saturation). High = good resource '
                                                 'and little built yet.',
                                  'pipeline_mw': 'MW of projects still in process or authorised but not yet '
                                                 'in service.'}},
             'data_quality': {'complete': True,
                              'warnings': [],
                              'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                        'age_hours': 0.5,
                                                        'stale': False,
                                                        'last_error': None,
                                                        'last_error_at': None},
                                          'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                                    'age_hours': 0.6,
                                                    'stale': False,
                                                    'last_error': 'wind_farms: icaen unreachable: '
                                                                  'ConnectError: [Errno 111] Connection '
                                                                  'refused; solar_plants: icaen unreachable: '
                                                                  'ConnectError: [Errno 111] Connection '
                                                                  'refused; self_consumption: icaen '
                                                                  'unreachable: ConnectError: [Errno 111] '
                                                                  'Connection refused; production_register: '
                                                                  'circuit open: source temporarily disabled '
                                                                  'after repeated failures',
                                                    'last_error_at': '2026-12-15T21:10:28.741082+00:00'}},
                              'coverage': {'weather': {'expected_days': 365,
                                                       'available_from': '2025-12-15',
                                                       'available_to': '2026-12-14',
                                                       'counties_without_data': [],
                                                       'counties_below_90pct': [],
                                                       'complete': True},
                                           'river_discharge': {'expected_days': 365,
                                                               'available_from': '2025-12-15',
                                                               'available_to': '2026-12-14',
                                                               'counties_without_data': [],
                                                               'counties_below_90pct': [],
                                                               'complete': True},
                                           'installations': {'production_register_last_year': 2023,
                                                             'has_projects': True}},
                              'notes': ['Weather is sampled at one representative point per county (ERA5 '
                                        'reanalysis for the past, forecast model for the last days and the '
                                        'next week).',
                                        'River discharge comes from the GloFAS model (5 km grid); the county '
                                        'value is the largest flow among several sampling points, as a proxy '
                                        'for its main river.']}},
 'county_profile': {'county': {'code': '33',
                               'name': 'Segrià',
                               'capital': 'Lleida',
                               'area_km2': 1396.12,
                               'lat': 41.5624,
                               'lon': 0.5317},
                    'resource': {'radiation_mj_m2_day': 17.16,
                                 'sunshine_hours_day': 10.1,
                                 'wind_mean_kmh': 9.41,
                                 'wind_power_density_w_m2': 23.84,
                                 'precipitation_mm_year': 507.8,
                                 'snowfall_cm_year': 1.2,
                                 'wind_max_kmh': 43.7,
                                 'river_discharge_m3s': 25.39},
                    'potential': {'solar': 0.8732, 'wind': 0.2781, 'hydro': 0.5684},
                    'installed_mw': {'solar': 105.626, 'wind': 141.6, 'hydro': 77.126},
                    'density_mw_km2': {'solar': 0.07566, 'wind': 0.10142, 'hydro': 0.05524},
                    'saturation': {'solar': 0.1949, 'wind': 0.4327, 'hydro': 0.145},
                    'opportunity': {'solar': 0.703, 'wind': 0.1578, 'hydro': 0.486, 'all': 0.4489},
                    'rank': {'solar': 10, 'wind': 15, 'hydro': 9, 'all': 4},
                    'capacity_trend': {'production_register:hydro': [{'year': 2010,
                                                                      'capacity_mw': 83.121,
                                                                      'installations': 23},
                                                                     {'year': 2011,
                                                                      'capacity_mw': 83.121,
                                                                      'installations': 23}],
                                       'production_register:solar': [{'year': 2010,
                                                                      'capacity_mw': 14.15,
                                                                      'installations': 162},
                                                                     {'year': 2011,
                                                                      'capacity_mw': 16.26,
                                                                      'installations': 183}],
                                       'production_register:wind': [{'year': 2010,
                                                                     'capacity_mw': 49.4,
                                                                     'installations': 1},
                                                                    {'year': 2011,
                                                                     'capacity_mw': 49.4,
                                                                     'installations': 1}],
                                       'self_consumption:solar': [{'year': 2013,
                                                                   'capacity_mw': 0.241,
                                                                   'installations': 4},
                                                                  {'year': 2014,
                                                                   'capacity_mw': 0.099,
                                                                   'installations': 1}]},
                    'projects': [{'dataset': 'wind_farms',
                                  'project_id': 'name:almatret',
                                  'name': 'Almatret',
                                  'technology': 'wind',
                                  'municipality': 'Almatret',
                                  'capacity_mw': 49.4,
                                  'total_capacity_mw': 49.4,
                                  'status': 'in_service',
                                  'status_raw': 'En servei',
                                  'holder': 'EÒLICA Almatret, SL'},
                                 {'dataset': 'wind_farms',
                                  'project_id': 'name:els escambrons',
                                  'name': 'Els Escambrons',
                                  'technology': 'wind',
                                  'municipality': 'Almatret',
                                  'capacity_mw': 48.0,
                                  'total_capacity_mw': 48.0,
                                  'status': 'in_service',
                                  'status_raw': 'En servei',
                                  'holder': 'EMPORDÀ VENT, SL'}],
                    'meta': {'period': {'date_from': '2025-12-15', 'date_to': '2026-12-14', 'days': 365},
                             'metrics': {'potential': '0-1. Quality of the natural resource compared with '
                                                      'the other counties (1 = best in Catalonia).',
                                         'installed_mw': 'Megawatts already in service in the county.',
                                         'density_mw_km2': 'Installed MW per km² of county area, so big and '
                                                           'small counties are comparable.',
                                         'saturation': '0-1. Installed density relative to the 90th '
                                                       'percentile of the counties with capacity (1 = among '
                                                       'the most crowded).',
                                         'opportunity': '0-1. potential × (1 − saturation). High = good '
                                                        'resource and little built yet.',
                                         'pipeline_mw': 'MW of projects still in process or authorised but '
                                                        'not yet in service.'}},
                    'data_quality': {'complete': True,
                                     'warnings': [],
                                     'sources': {'openmeteo': {'last_successful_run': '2026-12-15T21:10:07.166296+00:00',
                                                               'age_hours': 0.5,
                                                               'stale': False,
                                                               'last_error': None,
                                                               'last_error_at': None},
                                                 'icaen': {'last_successful_run': '2026-12-15T21:02:16.788051+00:00',
                                                           'age_hours': 0.6,
                                                           'stale': False,
                                                           'last_error': 'wind_farms: icaen unreachable: '
                                                                         'ConnectError: [Errno 111] '
                                                                         'Connection refused; solar_plants: '
                                                                         'icaen unreachable: ConnectError: '
                                                                         '[Errno 111] Connection refused; '
                                                                         'self_consumption: icaen '
                                                                         'unreachable: ConnectError: [Errno '
                                                                         '111] Connection refused; '
                                                                         'production_register: circuit open: '
                                                                         'source temporarily disabled after '
                                                                         'repeated failures',
                                                           'last_error_at': '2026-12-15T21:10:28.741082+00:00'}},
                                     'coverage': {'weather': {'expected_days': 365,
                                                              'available_from': '2025-12-15',
                                                              'available_to': '2026-12-14',
                                                              'counties_without_data': [],
                                                              'counties_below_90pct': [],
                                                              'complete': True},
                                                  'river_discharge': {'expected_days': 365,
                                                                      'available_from': '2025-12-15',
                                                                      'available_to': '2026-12-14',
                                                                      'counties_without_data': [],
                                                                      'counties_below_90pct': [],
                                                                      'complete': True},
                                                  'installations': {'production_register_last_year': 2023,
                                                                    'has_projects': True}},
                                     'notes': ['Weather is sampled at one representative point per county '
                                               '(ERA5 reanalysis for the past, forecast model for the last '
                                               'days and the next week).',
                                               'River discharge comes from the GloFAS model (5 km grid); the '
                                               'county value is the largest flow among several sampling '
                                               'points, as a proxy for its main river.']}},
 'etl_run': {'run_id': 'b89919b9-5667-4009-9fcd-d3dab953d629',
             'source': 'icaen',
             'status': 'failed',
             'fetched': 0,
             'stored': 0,
             'error': 'wind_farms: icaen unreachable: ConnectError: [Errno 111] Connection refused; '
                      'solar_plants: icaen unreachable: ConnectError: [Errno 111] Connection refused; '
                      'self_consumption: icaen unreachable: ConnectError: [Errno 111] Connection refused; '
                      'production_register: circuit open: source temporarily disabled after repeated '
                      'failures',
             'started_at': '2026-12-15T21:10:11.891020+00:00',
             'finished_at': '2026-12-15T21:10:28.741082+00:00',
             'trigger': 'manual',
             'reused': False,
             'served_from': 'ingestion_service'},
 'etl_run_started': {'run_id': 'b89919b9-5667-4009-9fcd-d3dab953d629',
                     'source': 'icaen',
                     'status': 'queued',
                     'fetched': 0,
                     'stored': 0,
                     'error': 'wind_farms: icaen unreachable: ConnectError: [Errno 111] Connection refused; '
                              'solar_plants: icaen unreachable: ConnectError: [Errno 111] Connection '
                              'refused; self_consumption: icaen unreachable: ConnectError: [Errno 111] '
                              'Connection refused; production_register: circuit open: source temporarily '
                              'disabled after repeated failures',
                     'started_at': None,
                     'finished_at': None,
                     'trigger': 'manual',
                     'reused': False,
                     'served_from': 'ingestion_service'},
 'etl_history': {'items': [{'run_id': 'b89919b9-5667-4009-9fcd-d3dab953d629',
                            'source': 'icaen',
                            'status': 'failed',
                            'fetched': 0,
                            'stored': 0,
                            'errors': 4,
                            'error': 'wind_farms: icaen unreachable: ConnectError: [Errno 111] Connection '
                                     'refused; solar_plants: icaen unreachable: ConnectError: [Errno 111] '
                                     'Connection refused; self_consumption: icaen unreachable: ConnectError: '
                                     '[Errno 111] Connection refused; production_register: circuit open: '
                                     'source temporarily disabled after repeated failures',
                            'started_at': '2026-12-15T21:10:11.891020+00:00',
                            'finished_at': '2026-12-15T21:10:28.741082+00:00',
                            'trigger': 'manual',
                            'requested_by': None,
                            'created_at': '2026-12-15T21:10:11.887234+00:00',
                            'details': {'steps': {'wind_farms': {'status': 'failed',
                                                                 'fetched': 0,
                                                                 'stored': 0,
                                                                 'error': 'icaen unreachable: ConnectError: '
                                                                          '[Errno 111] Connection refused'},
                                                  'solar_plants': {'status': 'failed',
                                                                   'fetched': 0,
                                                                   'stored': 0,
                                                                   'error': 'icaen unreachable: '
                                                                            'ConnectError: [Errno 111] '
                                                                            'Connection refused'},
                                                  'self_consumption': {'status': 'failed',
                                                                       'fetched': 0,
                                                                       'stored': 0,
                                                                       'error': 'icaen unreachable: '
                                                                                'ConnectError: [Errno 111] '
                                                                                'Connection refused'},
                                                  'production_register': {'status': 'failed',
                                                                          'fetched': 0,
                                                                          'stored': 0,
                                                                          'error': 'circuit open: source '
                                                                                   'temporarily disabled '
                                                                                   'after repeated '
                                                                                   'failures'}}}},
                           {'run_id': 'c9571303-a0b1-40f5-8c2c-40fa420f1c78',
                            'source': 'icaen',
                            'status': 'succeeded',
                            'fetched': 3582,
                            'stored': 2123,
                            'errors': 0,
                            'error': None,
                            'started_at': '2026-12-15T21:02:10.261753+00:00',
                            'finished_at': '2026-12-15T21:02:16.788051+00:00',
                            'trigger': 'schedule',
                            'requested_by': None,
                            'created_at': '2026-12-15T21:02:10.246887+00:00',
                            'details': {'steps': {'wind_farms': {'status': 'succeeded',
                                                                 'fetched': 152,
                                                                 'stored': 151,
                                                                 'skipped': 0},
                                                  'solar_plants': {'status': 'succeeded',
                                                                   'fetched': 379,
                                                                   'stored': 376,
                                                                   'skipped': 1},
                                                  'self_consumption': {'status': 'succeeded',
                                                                       'fetched': 1893,
                                                                       'stored': 438,
                                                                       'imputed_installations': 17590},
                                                  'production_register': {'status': 'succeeded',
                                                                          'fetched': 1158,
                                                                          'stored': 1158}}}}],
                 'pagination': {'page': 1, 'limit': 2, 'total': 2, 'pages': 1}},
 'admin_raw': {'items': [{'dataset': 'self_consumption',
                          'county_code': '01',
                          'technology': 'solar',
                          'year': 2021,
                          'capacity_mw': 3.2112,
                          'installations': 153,
                          'updated_at': '2026-12-15T21:02:14.811273+00:00'},
                         {'dataset': 'self_consumption',
                          'county_code': '01',
                          'technology': 'solar',
                          'year': 2019,
                          'capacity_mw': 0.213,
                          'installations': 9,
                          'updated_at': '2026-12-15T21:02:14.811273+00:00'}],
               'pagination': {'page': 1, 'limit': 2, 'total': 1596, 'pages': 798}},
 'admin_usage': {'window_hours': 24,
                 'totals': {'requests': 50,
                            'errors': 1,
                            'error_rate': 0.02,
                            'server_error_rate': 0.0,
                            'avg_ms': 125.6,
                            'by_status': {'201': 1, '200': 47, '401': 1, '202': 1}},
                 'per_endpoint': [{'method': 'POST',
                                   'path': '/auth/login',
                                   'requests': 11,
                                   'errors': 0,
                                   'error_rate': 0.0,
                                   'avg_ms': 442.6,
                                   'max_ms': 477.1,
                                   'p50_ms': 440.0,
                                   'p95_ms': 468.7},
                                  {'method': 'GET',
                                   'path': '/analytics/summary',
                                   'requests': 7,
                                   'errors': 1,
                                   'error_rate': 0.1429,
                                   'avg_ms': 26.4,
                                   'max_ms': 80.5,
                                   'p50_ms': 11.0,
                                   'p95_ms': 73.9}],
                 'per_user': [{'user_id': 1,
                               'email': 'admin@wattperweather.cat',
                               'requests': 43,
                               'errors': 0},
                              {'user_id': 3, 'email': 'demo@example.com', 'requests': 5, 'errors': 0}],
                 'timeline': [{'hour': '2026-12-15 21:00:00+00:00', 'requests': 50, 'errors': 1}],
                 'analytics_cache': {'enabled': True,
                                     'entries': 9,
                                     'hits': 24,
                                     'misses': 11,
                                     'ttl_seconds': 300}},
 'users': {'page': 1,
           'limit': 2,
           'total': 2,
           'pages': 1,
           'items': [{'id': 1,
                      'email': 'admin@wattperweather.cat',
                      'full_name': 'Administrator',
                      'role': 'admin',
                      'is_active': True,
                      'created_at': '2026-12-15T21:01:32.948785Z',
                      'updated_at': '2026-12-15T21:38:47.435048Z',
                      'last_login_at': '2026-12-15T21:38:47.432335Z',
                      'deleted_at': None},
                     {'id': 3,
                      'email': 'demo@example.com',
                      'full_name': 'Demo',
                      'role': 'user',
                      'is_active': True,
                      'created_at': '2026-12-15T21:10:40.553003Z',
                      'updated_at': '2026-12-15T21:38:47.878877Z',
                      'last_login_at': '2026-12-15T21:38:47.876581Z',
                      'deleted_at': None}]},
 'favorites': {'items': [{'county_code': '33',
                          'county_name': 'Segrià',
                          'note': 'Good sun, little built',
                          'alert_metric': None,
                          'alert_threshold': None,
                          'current_value': None,
                          'alert_triggered': False,
                          'opportunity': {'solar': 0.703, 'wind': 0.1578, 'hydro': 0.486, 'all': 0.4489}}]},
 'favorite': {'county_code': '33',
              'county_name': 'Segrià',
              'note': 'Good sun, little built',
              'alert_metric': None,
              'alert_threshold': None,
              'current_value': None,
              'alert_triggered': False,
              'opportunity': {'solar': 0.703, 'wind': 0.1578, 'hydro': 0.486, 'all': 0.4489}},
 'etl_events': 'data: {"run_id": "b89919b9-5667-4009-9fcd-d3dab953d629", "fetched": 1032, "stored": 1032, '
               '"errors": 0, "message": "weather_archive: 8 counties", "status": "running", "finished": '
               'false}\n'
               '\n'}


def ok(name: str, status: int = 200, description: str = "Successful response",
       media_type: str = "application/json") -> dict:
    """OpenAPI ``responses`` entry with an example body."""
    return {status: {"description": description, "content": {media_type: {"example": EXAMPLES[name]}}}}
