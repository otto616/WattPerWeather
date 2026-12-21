| Run | Endpoint | Requests | RPS | Median ms | p95 ms | Error rate |
|---|---|---:|---:|---:|---:|---:|
| 1-nocache_u10 | analytics/opportunity-ranking | 795 | 13.4 | 18 | 35 | 0.00 % |
| 1-nocache_u10 | analytics/potential-vs-installed | 531 | 9.0 | 17 | 32 | 0.00 % |
| 1-nocache_u10 | counties | 531 | 9.0 | 4 | 11 | 0.00 % |
| 1-nocache_u10 | Aggregated | 1857 | 31.4 | 16 | 31 | 0.00 % |
| 1-nocache_u50 | analytics/opportunity-ranking | 3654 | 61.7 | 19 | 170 | 0.00 % |
| 1-nocache_u50 | analytics/potential-vs-installed | 2524 | 42.6 | 18 | 180 | 0.00 % |
| 1-nocache_u50 | counties | 2406 | 40.6 | 4 | 75 | 0.00 % |
| 1-nocache_u50 | Aggregated | 8584 | 144.9 | 16 | 140 | 0.00 % |
| 2-cache_u10 | analytics/opportunity-ranking | 801 | 13.5 | 8 | 17 | 0.00 % |
| 2-cache_u10 | analytics/potential-vs-installed | 548 | 9.3 | 8 | 16 | 0.00 % |
| 2-cache_u10 | counties | 548 | 9.3 | 8 | 16 | 0.00 % |
| 2-cache_u10 | Aggregated | 1897 | 32.1 | 8 | 16 | 0.00 % |
| 2-cache_u50 | analytics/opportunity-ranking | 4127 | 69.8 | 4 | 9 | 0.00 % |
| 2-cache_u50 | analytics/potential-vs-installed | 2714 | 45.9 | 3 | 8 | 0.00 % |
| 2-cache_u50 | counties | 2758 | 46.7 | 3 | 8 | 0.00 % |
| 2-cache_u50 | Aggregated | 9599 | 162.4 | 3 | 8 | 0.00 % |
| 3-grpc_u10 | etl/results direct DB | 944 | 16.0 | 7 | 15 | 0.00 % |
| 3-grpc_u10 | etl/results via gRPC | 968 | 16.4 | 9 | 17 | 0.00 % |
| 3-grpc_u10 | Aggregated | 1912 | 32.3 | 8 | 16 | 0.00 % |
| 3-grpc_u50 | etl/results direct DB | 4828 | 81.7 | 3 | 7 | 0.00 % |
| 3-grpc_u50 | etl/results via gRPC | 4827 | 81.7 | 4 | 8 | 0.00 % |
| 3-grpc_u50 | Aggregated | 9655 | 163.3 | 3 | 8 | 0.00 % |
| final-1-nocache_u10 | analytics/opportunity-ranking | 816 | 13.8 | 17 | 28 | 0.00 % |
| final-1-nocache_u10 | analytics/potential-vs-installed | 548 | 9.3 | 16 | 27 | 0.00 % |
| final-1-nocache_u10 | counties | 518 | 8.8 | 3 | 8 | 0.00 % |
| final-1-nocache_u10 | Aggregated | 1882 | 31.8 | 15 | 26 | 0.00 % |
| final-1-nocache_u50 | analytics/opportunity-ranking | 3953 | 66.9 | 16 | 35 | 0.00 % |
| final-1-nocache_u50 | analytics/potential-vs-installed | 2741 | 46.4 | 15 | 34 | 0.00 % |
| final-1-nocache_u50 | counties | 2671 | 45.2 | 3 | 11 | 0.00 % |
| final-1-nocache_u50 | Aggregated | 9365 | 158.5 | 14 | 31 | 0.00 % |
| final-1b-nocache-repeat_u50 | analytics/opportunity-ranking | 4032 | 68.2 | 16 | 39 | 0.00 % |
| final-1b-nocache-repeat_u50 | analytics/potential-vs-installed | 2645 | 44.8 | 15 | 39 | 0.00 % |
| final-1b-nocache-repeat_u50 | counties | 2623 | 44.4 | 3 | 13 | 0.00 % |
| final-1b-nocache-repeat_u50 | Aggregated | 9300 | 157.4 | 14 | 35 | 0.00 % |
| final-2-cache_u10 | analytics/opportunity-ranking | 781 | 13.2 | 9 | 16 | 0.00 % |
| final-2-cache_u10 | analytics/potential-vs-installed | 572 | 9.7 | 7 | 13 | 0.00 % |
| final-2-cache_u10 | counties | 571 | 9.6 | 7 | 14 | 0.00 % |
| final-2-cache_u10 | Aggregated | 1924 | 32.5 | 8 | 15 | 0.00 % |
| final-2-cache_u50 | analytics/opportunity-ranking | 4142 | 70.1 | 4 | 8 | 0.00 % |
| final-2-cache_u50 | analytics/potential-vs-installed | 2831 | 47.9 | 3 | 7 | 0.00 % |
| final-2-cache_u50 | counties | 2794 | 47.3 | 3 | 8 | 0.00 % |
| final-2-cache_u50 | Aggregated | 9767 | 165.3 | 3 | 8 | 0.00 % |
| final-3-grpc_u10 | etl/results direct DB | 966 | 16.3 | 7 | 13 | 0.00 % |
| final-3-grpc_u10 | etl/results via gRPC | 942 | 15.9 | 8 | 16 | 0.00 % |
| final-3-grpc_u10 | Aggregated | 1908 | 32.3 | 8 | 15 | 0.00 % |
| final-3-grpc_u50 | etl/results direct DB | 4787 | 81.0 | 3 | 6 | 0.00 % |
| final-3-grpc_u50 | etl/results via gRPC | 4879 | 82.6 | 4 | 7 | 0.00 % |
| final-3-grpc_u50 | Aggregated | 9666 | 163.6 | 3 | 7 | 0.00 % |
