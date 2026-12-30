@echo off
chcp 65001 > nul
title LAB 02 - RPC STUB CO MARSHALLING
cd /d "%~dp0"
echo ====================================================================
echo   DANG CHAY DEMO RPC STUB CO MARSHALLING (TCP SOCKET)
echo ====================================================================
echo.
python run_demo.py
echo.
echo ====================================================================
echo   DANG CHAY BO KIEM THU TU DONG (UNIT TESTS)
echo ====================================================================
echo.
python test_rpc_stub.py
echo.
echo ====================================================================
echo   HOAN TAT. NHAN PHIM BAT KY DE DONG CUA SO.
echo ====================================================================
pause > nul
