# M2 · Unit Economics Margin Build-Up (Since Launch)

- **Scripts:** [unit_economics.py](unit_economics.py) | [unit_economics.sql](unit_economics.sql)
- **Cost Inputs:** [cost_sheet.json](../00_dataset/cost_sheet.json) & [cost_rider_by_hour.csv](../00_dataset/cost_rider_by_hour.csv)
- **Formula:** `Net Revenue = 22% × (GMV − Discount) + Delivery Fee` | `Packaging = ₹7/order` | `Rider = ₹58 (00–03), ₹42 (04–05, 22–23), ₹34 (06–21)` | `Night Store Cost = ₹2,300/night × 16 night stores × 56 nights = ₹2,060,800` *(0 orders in 04–06)*

## 1. Margin Build-Up by Hour Band
| Hour Band | Orders | Avg GMV | Avg Disc | Avg Del Fee | Avg Net Rev | Rider Cost | Pkg Cost | Store Cost/Ord | **CM / Order** | **Total CM (₹)** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00–04 Night** | 29,343 | ₹475.08 | ₹10.84 | ₹11.58 | ₹113.71 | ₹58.00 | ₹7.00 | ₹70.23 | **-₹21.52** | **-₹6,31,513** |
| **06–22 Day** | 129,727 | ₹575.28 | ₹11.73 | ₹15.00 | ₹138.98 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.98** | **+₹1,27,10,941** |
| **22–24 Late Eve** | 14,656 | ₹575.48 | ₹11.74 | ₹15.00 | ₹139.02 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.02** | **+₹13,19,373** |

## 2. Margin Build-Up by City × Hour Band
| City | Hour Band | Orders | Avg GMV | Avg Net Rev | Rider | Pkg | Store Cost/Ord | **CM / Order** | **Total CM (₹)** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 00–04 Night | 10,070 | ₹477.32 | ₹114.39 | ₹58.00 | ₹7.00 | ₹51.16 | **-₹1.77** | -₹17,816 |
| Bengaluru | 06–22 Day | 43,722 | ₹574.87 | ₹138.91 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.91** | +₹42,80,655 |
| Bengaluru | 22–24 Late Eve | 4,957 | ₹570.44 | ₹137.85 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹88.85** | +₹4,40,440 |
| **Mumbai** | 00–04 Night | 8,973 | ₹472.94 | ₹113.01 | ₹58.00 | ₹7.00 | ₹57.42 | **-₹9.41** | -₹84,422 |
| Mumbai | 06–22 Day | 39,821 | ₹574.83 | ₹138.91 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.91** | +₹38,98,851 |
| Mumbai | 22–24 Late Eve | 4,532 | ₹577.30 | ₹139.41 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.41** | +₹4,09,716 |
| **Gurugram** | 00–04 Night | 5,239 | ₹471.39 | ₹112.68 | ₹58.00 | ₹7.00 | ₹98.34 | **-₹50.65** | -₹2,65,380 |
| Gurugram | 06–22 Day | 23,159 | ₹577.67 | ₹139.46 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹98.46** | +₹22,80,126 |
| Gurugram | 22–24 Late Eve | 2,611 | ₹575.90 | ₹139.26 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹90.26** | +₹2,35,676 |
| **Hyderabad** | 00–04 Night | 5,061 | ₹478.21 | ₹114.65 | ₹58.00 | ₹7.00 | ₹101.80 | **-₹52.14** | -₹2,63,896 |
| Hyderabad | 06–22 Day | 23,025 | ₹574.43 | ₹138.78 | ₹34.00 | ₹7.00 | ₹0.00 | **+₹97.78** | +₹22,51,309 |
| Hyderabad | 22–24 Late Eve | 2,556 | ₹581.59 | ₹140.37 | ₹42.00 | ₹7.00 | ₹0.00 | **+₹91.37** | +₹2,33,540 |

## Conclusion
**Are night orders margin-positive?** **No** (`-₹21.52/order`). Variable contribution before store costs is **+₹48.71/order** (`₹113.71 - ₹58 - ₹7`), requiring **47.2 orders/store-night** to cover the `₹2,300` fixed store cost. Bengaluru (`45.0/store-night`) and Mumbai (`40.1`) are close to break-even, whereas Hyderabad (`22.6`) and Gurugram (`23.4`) bleed **83.8%** of total night losses.
