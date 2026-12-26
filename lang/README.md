# 陣列越界：Fortran 與 COBOL

4 格的表格後面，緊接著一個「下一步」號碼。寫 5 筆，看號碼會不會被改掉。這和《超級瑪利歐兄弟》的清單溢位是同一類錯誤。

| | 寫 4 筆 | 寫 5 筆 |
|---|---|---|
| `gfortran oob.f90` | step = 1 | **step = 99** |
| `gfortran -fcheck=bounds oob.f90` | step = 1 | 停下來：Index '5' ... above upper bound of 4 |
| `cobc -x oob.cob` | step = 01 | **step = 99** |
| `cobc -x -debug oob.cob` | step = 01 | 停下來：subscript of 'SLOT' out of bounds: 5 |

2026-12-27 實測：gfortran 15.2.0、GnuCOBOL 3.1.2。這只證明「隔壁的資料會被改掉」，沒有做到執行任意程式。

An out-of-bounds write changes the neighbouring variable in both languages unless bounds checks are switched on. This shows data corruption only, not code execution.
