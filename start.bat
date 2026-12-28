@echo off
chcp 65001 >nul
title 密码保险箱启动器

echo 正在启动密码保险箱...
if exist "dist\PasswordVault.exe" (
    start "" "dist\PasswordVault.exe"
) else (
    py main.py
)
exit
