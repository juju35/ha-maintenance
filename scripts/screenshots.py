"""Render the Maintenance card and panel with mock data and save the README screenshots.

Usage: python scripts/screenshots.py  (needs `pip install playwright pillow`, `playwright install chromium`, and ffmpeg
for the GIF). CHROMIUM_PATH=/path/to/chrome to use another browser. The clock is frozen so the dates stay the same.
A file is only rewritten when its decoded pixels change: an unchanged render leaves no diff to commit.
"""

import json
import os
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "custom_components/maintenance/frontend"
OUT = ROOT / "screenshots"
NOW = "2026-11-20T18:00:00+01:00"
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")

THEMES = {
    "light": {
        "--primary-background-color": "#e8eaed",
        "--secondary-background-color": "#f1f2f4",
        "--card-background-color": "#ffffff",
        "--primary-text-color": "#212121",
        "--secondary-text-color": "#727272",
        "--divider-color": "rgba(0,0,0,.12)",
    },
    "dark": {
        "--primary-background-color": "#111111",
        "--secondary-background-color": "#262626",
        "--card-background-color": "#1c1c1c",
        "--primary-text-color": "#e1e1e1",
        "--secondary-text-color": "#9b9b9b",
        "--divider-color": "rgba(225,225,225,.12)",
    },
}
COMMON = {"--success-color": "#43a047", "--warning-color": "#ffa600", "--error-color": "#db4437"}


# Material Design Icons paths used by the card and the panel (from @mdi/js).
ICONS = {
    "mdi:calendar-month-outline": "M7 11H9V13H7V11M21 5V19C21 20.11 20.11 21 19 21H5C3.89 21 3 20.1 3 19V5C3 3.9 3.9 3 5 3H6V1H8V3H16V1H18V3H19C20.11 3 21 3.9 21 5M5 7H19V5H5V7M19 19V9H5V19H19M15 13V11H17V13H15M11 13V11H13V13H11M7 15H9V17H7V15M15 17V15H17V17H15M11 17V15H13V17H11Z",
    "mdi:history": "M13.5,8H12V13L16.28,15.54L17,14.33L13.5,12.25V8M13,3A9,9 0 0,0 4,12H1L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3",
    "mdi:solar-panel": "M4,2H20A2,2 0 0,1 22,4V14A2,2 0 0,1 20,16H15V20H18V22H13V16H11V22H6V20H9V16H4A2,2 0 0,1 2,14V4A2,2 0 0,1 4,2M4,4V8H11V4H4M4,14H11V10H4V14M20,14V10H13V14H20M20,4H13V8H20V4Z",
    "mdi:wrench-clock": "M10 6.2C10 4.3 8.8 2.6 7 2V5.7H4V2C2.2 2.6 1 4.3 1 6.2C1 8.1 2.2 9.8 4 10.4V21.4C4 21.8 4.2 22 4.5 22H6.5C6.8 22 7 21.8 7 21.5V10.5C8.8 9.9 10 8.2 10 6.2M16 8C16 8 15.9 8 16 8C12.1 8.1 9 11.2 9 15C9 18.9 12.1 22 16 22S23 18.9 23 15 19.9 8 16 8M16 20C13.2 20 11 17.8 11 15S13.2 10 16 10 21 12.2 21 15 18.8 20 16 20M15 11V16L18.6 18.2L19.4 17L16.5 15.3V11H15Z",
    "mdi:plus": "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
    "mdi:brush": "M20.71,4.63L19.37,3.29C19,2.9 18.35,2.9 17.96,3.29L9,12.25L11.75,15L20.71,6.04C21.1,5.65 21.1,5 20.71,4.63M7,14A3,3 0 0,0 4,17C4,18.31 2.84,19 2,19C2.92,20.22 4.5,21 6,21A4,4 0 0,0 10,17A3,3 0 0,0 7,14Z",
    "mdi:brush-variant": "M8 3C5.79 3 4 4.79 4 7V14C4 15.1 4.9 16 6 16H9V20C9 21.1 9.9 22 11 22H13C14.1 22 15 21.1 15 20V16H18C19.1 16 20 15.1 20 14V3H8M8 5H12V7H14V5H15V9H17V5H18V10H6V7C6 5.9 6.9 5 8 5M6 14V12H18V14H6Z",
    "mdi:air-filter": "M19,18.31V20A2,2 0 0,1 17,22H7A2,2 0 0,1 5,20V16.3C4.54,16.12 3.95,16 3,16A1,1 0 0,1 2,15A1,1 0 0,1 3,14C3.82,14 4.47,14.08 5,14.21V12.3C4.54,12.12 3.95,12 3,12A1,1 0 0,1 2,11A1,1 0 0,1 3,10C3.82,10 4.47,10.08 5,10.21V8.3C4.54,8.12 3.95,8 3,8A1,1 0 0,1 2,7A1,1 0 0,1 3,6C3.82,6 4.47,6.08 5,6.21V4A2,2 0 0,1 7,2H17A2,2 0 0,1 19,4V6.16C20.78,6.47 21.54,7.13 21.71,7.29C22.1,7.68 22.1,8.32 21.71,8.71C21.32,9.1 20.8,9.09 20.29,8.71V8.71C20.29,8.71 19.25,8 17,8C15.74,8 14.91,8.41 13.95,8.9C12.91,9.41 11.74,10 10,10C9.64,10 9.31,10 9,9.96V7.95C9.3,8 9.63,8 10,8C11.26,8 12.09,7.59 13.05,7.11C14.09,6.59 15.27,6 17,6V4H7V20H17V18C18.5,18 18.97,18.29 19,18.31M17,10C15.27,10 14.09,10.59 13.05,11.11C12.09,11.59 11.26,12 10,12C9.63,12 9.3,12 9,11.95V13.96C9.31,14 9.64,14 10,14C11.74,14 12.91,13.41 13.95,12.9C14.91,12.42 15.74,12 17,12C19.25,12 20.29,12.71 20.29,12.71V12.71C20.8,13.1 21.32,13.1 21.71,12.71C22.1,12.32 22.1,11.69 21.71,11.29C21.5,11.08 20.25,10 17,10M17,14C15.27,14 14.09,14.59 13.05,15.11C12.09,15.59 11.26,16 10,16C9.63,16 9.3,16 9,15.95V17.96C9.31,18 9.64,18 10,18C11.74,18 12.91,17.41 13.95,16.9C14.91,16.42 15.74,16 17,16C19.25,16 20.29,16.71 20.29,16.71V16.71C20.8,17.1 21.32,17.1 21.71,16.71C22.1,16.32 22.1,15.69 21.71,15.29C21.5,15.08 20.25,14 17,14Z",
    "mdi:water-outline": "M12,3.77L11.25,4.61C11.25,4.61 9.97,6.06 8.68,7.94C7.39,9.82 6,12.07 6,14.23A6,6 0 0,0 12,20.23A6,6 0 0,0 18,14.23C18,12.07 16.61,9.82 15.32,7.94C14.03,6.06 12.75,4.61 12.75,4.61L12,3.77M12,6.9C12.44,7.42 12.84,7.85 13.68,9.07C14.89,10.83 16,13.07 16,14.23C16,16.45 14.22,18.23 12,18.23C9.78,18.23 8,16.45 8,14.23C8,13.07 9.11,10.83 10.32,9.07C11.16,7.85 11.56,7.42 12,6.9Z",
    "mdi:smoke-detector": "M12,18A6,6 0 0,0 18,12C18,8.68 15.31,6 12,6C8.68,6 6,8.68 6,12A6,6 0 0,0 12,18M19,3A2,2 0 0,1 21,5V19A2,2 0 0,1 19,21H5C3.89,21 3,20.1 3,19V5C3,3.89 3.89,3 5,3H19M8,12A4,4 0 0,1 12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12Z",
    "mdi:water-boiler": "M8 2C6.89 2 6 2.89 6 4V16C6 17.11 6.89 18 8 18H9V20H6V22H9C10.11 22 11 21.11 11 20V18H13V20C13 21.11 13.89 22 15 22H18V20H15V18H16C17.11 18 18 17.11 18 16V4C18 2.89 17.11 2 16 2H8M12 4.97A2 2 0 0 1 14 6.97A2 2 0 0 1 12 8.97A2 2 0 0 1 10 6.97A2 2 0 0 1 12 4.97M10 14.5H14V16H10V14.5Z",
    "mdi:wrench": "M22.7,19L13.6,9.9C14.5,7.6 14,4.9 12.1,3C10.1,1 7.1,0.6 4.7,1.7L9,6L6,9L1.6,4.7C0.4,7.1 0.9,10.1 2.9,12.1C4.8,14 7.5,14.5 9.8,13.6L18.9,22.7C19.3,23.1 19.9,23.1 20.3,22.7L22.6,20.4C23.1,20 23.1,19.3 22.7,19Z",
    "mdi:check": "M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z",
    "mdi:shield-check-outline": "M21,11C21,16.55 17.16,21.74 12,23C6.84,21.74 3,16.55 3,11V5L12,1L21,5V11M12,21C15.75,20 19,15.54 19,11.22V6.3L12,3.18L5,6.3V11.22C5,15.54 8.25,20 12,21M10,17L6,13L7.41,11.59L10,14.17L16.59,7.58L18,9",
    "mdi:clock-alert-outline": "M11 7V13L16.2 16.1L17 14.9L12.5 12.2V7H11M20 12V18H22V12H20M20 20V22H22V20H20M18 20C16.3 21.3 14.3 22 12 22C6.5 22 2 17.5 2 12S6.5 2 12 2C16.8 2 20.9 5.4 21.8 10H19.7C18.8 6.6 15.7 4 12 4C7.6 4 4 7.6 4 12S7.6 20 12 20C14.4 20 16.5 18.9 18 17.3V20Z",
    "mdi:shield-off-outline": "M1,4.27L3,6.27V11C3,16.55 6.84,21.74 12,23C13.87,22.54 15.57,21.56 16.97,20.24L19.23,22.5L20.5,21.22L2.28,3L1,4.27M12,21C8.25,20 5,15.54 5,11.22V8.27L15.59,18.86C14.53,19.89 13.3,20.65 12,21M21,5V11C21,13.28 20.35,15.5 19.23,17.4L17.77,15.95C18.54,14.5 19,12.84 19,11.22V6.3L12,3.18L7.16,5.34L5.65,3.82L12,1L21,5Z",
    "mdi:file-document-outline": "M6,2A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V8L14,2H6M6,4H13V9H18V20H6V4M8,12V14H16V12H8M8,16V18H13V16H8Z",
    "mdi:phone-outline": "M20,15.5C18.8,15.5 17.5,15.3 16.4,14.9C16.3,14.9 16.2,14.9 16.1,14.9C15.8,14.9 15.6,15 15.4,15.2L13.2,17.4C10.4,15.9 8,13.6 6.6,10.8L8.8,8.6C9.1,8.3 9.2,7.9 9,7.6C8.7,6.5 8.5,5.2 8.5,4C8.5,3.5 8,3 7.5,3H4C3.5,3 3,3.5 3,4C3,13.4 10.6,21 20,21C20.5,21 21,20.5 21,20V16.5C21,16 20.5,15.5 20,15.5M5,5H6.5C6.6,5.9 6.8,6.8 7,7.6L5.8,8.8C5.4,7.6 5.1,6.3 5,5M19,19C17.7,18.9 16.4,18.6 15.2,18.2L16.4,17C17.2,17.2 18.1,17.4 19,17.4V19Z",
    "mdi:lifebuoy": "M19.79,15.41C20.74,13.24 20.74,10.75 19.79,8.59L17.05,9.83C17.65,11.21 17.65,12.78 17.06,14.17L19.79,15.41M15.42,4.21C13.25,3.26 10.76,3.26 8.59,4.21L9.83,6.94C11.22,6.35 12.79,6.35 14.18,6.95L15.42,4.21M4.21,8.58C3.26,10.76 3.26,13.24 4.21,15.42L6.95,14.17C6.35,12.79 6.35,11.21 6.95,9.82L4.21,8.58M8.59,19.79C10.76,20.74 13.25,20.74 15.42,19.78L14.18,17.05C12.8,17.65 11.22,17.65 9.84,17.06L8.59,19.79M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22A10,10 0 0,1 2,12A10,10 0 0,1 12,2M12,8A4,4 0 0,0 8,12A4,4 0 0,0 12,16A4,4 0 0,0 16,12A4,4 0 0,0 12,8Z",
    "mdi:book-open-page-variant-outline": "M19 1L14 6V17L19 12.5V1M21 5V18.5C19.9 18.15 18.7 18 17.5 18C15.8 18 13.35 18.65 12 19.5V6C10.55 4.9 8.45 4.5 6.5 4.5C4.55 4.5 2.45 4.9 1 6V20.65C1 20.9 1.25 21.15 1.5 21.15C1.6 21.15 1.65 21.1 1.75 21.1C3.1 20.45 5.05 20 6.5 20C8.45 20 10.55 20.4 12 21.5C13.35 20.65 15.8 20 17.5 20C19.15 20 20.85 20.3 22.25 21.05C22.35 21.1 22.4 21.1 22.5 21.1C22.75 21.1 23 20.85 23 20.6V6C22.4 5.55 21.75 5.25 21 5M10 18.41C8.75 18.09 7.5 18 6.5 18C5.44 18 4.18 18.19 3 18.5V7.13C3.91 6.73 5.14 6.5 6.5 6.5C7.86 6.5 9.09 6.73 10 7.13V18.41Z",
    "mdi:chevron-down": "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
    "mdi:pencil-outline": "M14.06,9L15,9.94L5.92,19H5V18.08L14.06,9M17.66,3C17.41,3 17.15,3.1 16.96,3.29L15.13,5.12L18.88,8.87L20.71,7.04C21.1,6.65 21.1,6 20.71,5.63L18.37,3.29C18.17,3.09 17.92,3 17.66,3M14.06,6.19L3,17.25V21H6.75L17.81,9.94L14.06,6.19Z",
    "mdi:clock-outline": "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z",
    "mdi:paperclip": "M16.5,6V17.5A4,4 0 0,1 12.5,21.5A4,4 0 0,1 8.5,17.5V5A2.5,2.5 0 0,1 11,2.5A2.5,2.5 0 0,1 13.5,5V15.5A1,1 0 0,1 12.5,16.5A1,1 0 0,1 11.5,15.5V6H10V15.5A2.5,2.5 0 0,0 12.5,18A2.5,2.5 0 0,0 15,15.5V5A4,4 0 0,0 11,1A4,4 0 0,0 7,5V17.5A5.5,5.5 0 0,0 12.5,23A5.5,5.5 0 0,0 18,17.5V6H16.5Z",
    "mdi:file-check-outline": "M23.5 17L18.5 22L15 18.5L16.5 17L18.5 19L22 15.5L23.5 17M13.09 20H6V4H13V9H18V13.09C18.33 13.04 18.66 13 19 13S19.67 13.04 20 13.09V8L14 2H6C4.89 2 4 2.9 4 4V20C4 21.11 4.89 22 6 22H13.81C13.46 21.39 13.21 20.72 13.09 20Z",
    "mdi:close": "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
    "mdi:autorenew": "M12,6V9L16,5L12,1V4A8,8 0 0,0 4,12C4,13.57 4.46,15.03 5.24,16.26L6.7,14.8C6.25,13.97 6,13 6,12A6,6 0 0,1 12,6M18.76,7.74L17.3,9.2C17.74,10.04 18,11 18,12A6,6 0 0,1 12,18V15L8,19L12,23V20A8,8 0 0,0 20,12C20,10.43 19.54,8.97 18.76,7.74Z",
    "mdi:oil": "M22,12.5C22,12.5 24,14.67 24,16A2,2 0 0,1 22,18A2,2 0 0,1 20,16C20,14.67 22,12.5 22,12.5M6,6H10A1,1 0 0,1 11,7A1,1 0 0,1 10,8H9V10H11C11.74,10 12.39,10.4 12.73,11L19.24,7.24L22.5,9.13C23,9.4 23.14,10 22.87,10.5C22.59,10.97 22,11.14 21.5,10.86L19.4,9.65L15.75,15.97C15.41,16.58 14.75,17 14,17H5A2,2 0 0,1 3,15V12A2,2 0 0,1 5,10H7V8H6A1,1 0 0,1 5,7A1,1 0 0,1 6,6M5,12V15H14L16.06,11.43L12.6,13.43L11.69,12H5M0.38,9.21L2.09,7.5C2.5,7.11 3.11,7.11 3.5,7.5C3.89,7.89 3.89,8.5 3.5,8.91L1.79,10.62C1.4,11 0.77,11 0.38,10.62C0,10.23 0,9.6 0.38,9.21Z",
    "mdi:leaf": "M17,8C8,10 5.9,16.17 3.82,21.34L5.71,22L6.66,19.7C7.14,19.87 7.64,20 8,20C19,20 22,3 22,3C21,5 14,5.25 9,6.25C4,7.25 2,11.5 2,13.5C2,15.5 3.75,17.25 3.75,17.25C7,8 17,8 17,8Z",
    "mdi:robot-vacuum": "M12,2C14.65,2 17.19,3.06 19.07,4.93L17.65,6.35C16.15,4.85 14.12,4 12,4C9.88,4 7.84,4.84 6.35,6.35L4.93,4.93C6.81,3.06 9.35,2 12,2M3.66,6.5L5.11,7.94C4.39,9.17 4,10.57 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12C20,10.57 19.61,9.17 18.88,7.94L20.34,6.5C21.42,8.12 22,10.04 22,12A10,10 0 0,1 12,22A10,10 0 0,1 2,12C2,10.04 2.58,8.12 3.66,6.5M12,6A6,6 0 0,1 18,12C18,13.59 17.37,15.12 16.24,16.24L14.83,14.83C14.08,15.58 13.06,16 12,16C10.94,16 9.92,15.58 9.17,14.83L7.76,16.24C6.63,15.12 6,13.59 6,12A6,6 0 0,1 12,6M12,8A1,1 0 0,0 11,9A1,1 0 0,0 12,10A1,1 0 0,0 13,9A1,1 0 0,0 12,8Z",
    "mdi:air-purifier": "M11,9A4,4 0 0,1 15,13A4,4 0 0,1 11,17A4,4 0 0,1 7,13A4,4 0 0,1 11,9M11,11A2,2 0 0,0 9,13A2,2 0 0,0 11,15A2,2 0 0,0 13,13A2,2 0 0,0 11,11M7,4H14A4,4 0 0,1 18,8V9H16V8A2,2 0 0,0 14,6H7A2,2 0 0,0 5,8V20H16V18H18V22H3V8A4,4 0 0,1 7,4M16,11C18.5,11 18.5,9 21,9V11C18.5,11 18.5,13 16,13V11M16,15C18.5,15 18.5,13 21,13V15C18.5,15 18.5,17 16,17V15Z",
    "mdi:printer": "M18,3H6V7H18M19,12A1,1 0 0,1 18,11A1,1 0 0,1 19,10A1,1 0 0,1 20,11A1,1 0 0,1 19,12M16,19H8V14H16M19,8H5A3,3 0 0,0 2,11V17H6V21H18V17H22V11A3,3 0 0,0 19,8Z",
    "mdi:shield-home": "M11,13H13V16H16V11H18L12,6L6,11H8V16H11V13M12,1L21,5V11C21,16.55 17.16,21.74 12,23C6.84,21.74 3,16.55 3,11V5L12,1Z",
    "mdi:home": "M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z",
    "mdi:flower": "M3,13A9,9 0 0,0 12,22C12,17 7.97,13 3,13M12,5.5A2.5,2.5 0 0,1 14.5,8A2.5,2.5 0 0,1 12,10.5A2.5,2.5 0 0,1 9.5,8A2.5,2.5 0 0,1 12,5.5M5.6,10.25A2.5,2.5 0 0,0 8.1,12.75C8.63,12.75 9.12,12.58 9.5,12.31C9.5,12.37 9.5,12.43 9.5,12.5A2.5,2.5 0 0,0 12,15A2.5,2.5 0 0,0 14.5,12.5C14.5,12.43 14.5,12.37 14.5,12.31C14.88,12.58 15.37,12.75 15.9,12.75C17.28,12.75 18.4,11.63 18.4,10.25C18.4,9.25 17.81,8.4 16.97,8C17.81,7.6 18.4,6.74 18.4,5.75C18.4,4.37 17.28,3.25 15.9,3.25C15.37,3.25 14.88,3.41 14.5,3.69C14.5,3.63 14.5,3.56 14.5,3.5A2.5,2.5 0 0,0 12,1A2.5,2.5 0 0,0 9.5,3.5C9.5,3.56 9.5,3.63 9.5,3.69C9.12,3.41 8.63,3.25 8.1,3.25A2.5,2.5 0 0,0 5.6,5.75C5.6,6.74 6.19,7.6 7.03,8C6.19,8.4 5.6,9.25 5.6,10.25M12,22A9,9 0 0,0 21,13C16,13 12,17 12,22Z",
    "mdi:car": "M5,11L6.5,6.5H17.5L19,11M17.5,16A1.5,1.5 0 0,1 16,14.5A1.5,1.5 0 0,1 17.5,13A1.5,1.5 0 0,1 19,14.5A1.5,1.5 0 0,1 17.5,16M6.5,16A1.5,1.5 0 0,1 5,14.5A1.5,1.5 0 0,1 6.5,13A1.5,1.5 0 0,1 8,14.5A1.5,1.5 0 0,1 6.5,16M18.92,6C18.72,5.42 18.16,5 17.5,5H6.5C5.84,5 5.28,5.42 5.08,6L3,12V20A1,1 0 0,0 4,21H5A1,1 0 0,0 6,20V19H18V20A1,1 0 0,0 19,21H20A1,1 0 0,0 21,20V12L18.92,6Z",
    "mdi:devices": "M3 6H21V4H3C1.9 4 1 4.9 1 6V18C1 19.1 1.9 20 3 20H7V18H3V6M13 12H9V13.78C8.39 14.33 8 15.11 8 16C8 16.89 8.39 17.67 9 18.22V20H13V18.22C13.61 17.67 14 16.88 14 16S13.61 14.33 13 13.78V12M11 17.5C10.17 17.5 9.5 16.83 9.5 16S10.17 14.5 11 14.5 12.5 15.17 12.5 16 11.83 17.5 11 17.5M22 8H16C15.5 8 15 8.5 15 9V19C15 19.5 15.5 20 16 20H22C22.5 20 23 19.5 23 19V9C23 8.5 22.5 8 22 8M21 18H17V10H21V18Z",
    "mdi:clipboard-check-outline": "M19,3H14.82C14.4,1.84 13.3,1 12,1C10.7,1 9.6,1.84 9.18,3H5A2,2 0 0,0 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V5A2,2 0 0,0 19,3M12,3A1,1 0 0,1 13,4A1,1 0 0,1 12,5A1,1 0 0,1 11,4A1,1 0 0,1 12,3M7,7H17V5H19V19H5V5H7V7M7.5,13.5L9,12L11,14L15.5,9.5L17,11L11,17L7.5,13.5Z",
    "mdi:water": "M12,20A6,6 0 0,1 6,14C6,10 12,3.25 12,3.25C12,3.25 18,10 18,14A6,6 0 0,1 12,20Z",
}


def _consumable(entity_id, name, icon, category, source, status, percent=None, hours=None, days=None, device=None):
    short = name.split(" — ")[0]
    return {
        "id": entity_id, "kind": "consumable", "name": name, "short": short, "device": device, "icon": icon,
        "category": category, "source": source,
        "status": status, "percent": percent, "hours": hours, "days_left": days, "value": percent if percent is not None else hours,
        "can_reset": True,
    }  # fmt: skip


def _task(task_id, name, icon, category, status, days, every, unit):
    return {
        "id": f"task:{task_id}", "kind": "task", "name": name, "icon": icon, "category": category, "source": "",
        "status": status, "days_left": days, "every": every, "unit": unit, "percent": None, "hours": None,
    }  # fmt: skip


ITEMS = [
    _task("t1", "Descale the water heater", "mdi:water-boiler", "home", "overdue", -5, 12, "months"),
    {
        **_consumable("binary_sensor.vacuum_dirty_water", "Dirty water tank — Vacuum", "mdi:water", "vacuum", "Roborock", "overdue", device="Robot vacuum"),
        "state": "problem", "can_reset": False, "value": None,
    },
    _consumable("sensor.purifier_filter_life", "Purifier filter — Living room", "mdi:air-filter", "purifier", "HomeKit", "soon", 12, days=18, device="Living room purifier"),
    _consumable("sensor.printer_black_ink", "Black cartridge — Printer", "mdi:water-outline", "printer", "IPP", "soon", 9, device="Office printer"),
    _task("t2", "Test the smoke detectors", "mdi:smoke-detector", "safety", "soon", 3, 1, "months"),
    _consumable("sensor.vacuum_main_brush_left", "Main brush — Vacuum", "mdi:brush", "vacuum", "Roborock", "ok", 62, 186, 120, device="Robot vacuum"),
    _consumable("sensor.vacuum_filter_left", "Filter — Vacuum", "mdi:air-filter", "vacuum", "Roborock", "ok", 48, 72, 70, device="Robot vacuum"),
    _consumable("sensor.bedroom_purifier_filter", "Purifier filter — Bedroom", "mdi:air-filter", "purifier", "HomeKit", "ok", 71, device="Bedroom purifier"),
    _task("t3", "Boiler and ventilation service", "mdi:wrench", "home", "ok", 214, 12, "months"),
    _task("t4", "Clean the gutters", "mdi:leaf", "garden", "ok", 96, 6, "months"),
    {
        **_task("t7", "Clean the solar panels", "mdi:solar-panel", "home", "soon", None, 3, "level"),
        "reading": 2.7, "counter_unit": "%", "direction": "above",
    },
    {
        **_task("t6", "Car oil change", "mdi:oil", "vehicle", "ok", 61, 15000, "usage"),
        "remaining": 4200, "counter_unit": "km", "percent": 28, "repeat": "after_done",
    },
    {
        **_consumable("sensor.vacuum_mop_left", "Mop — Vacuum", "mdi:water", "vacuum", "Roborock", "unavailable", device="Robot vacuum"),
        "seen": {"date": "2026-11-17", "percent": 34},
    },
]  # fmt: skip
CALM = [
    {**i, "status": "ok", "days_left": abs(i["days_left"]) + 20 if i["days_left"] is not None else None}
    for i in ITEMS[5:]
    if i["status"] != "unavailable"
]


def counts(items):
    out = {s: sum(i["status"] == s for i in items) for s in ("overdue", "soon", "ok", "unavailable")}
    return {**out, "tracked": len(items), "done_month": 5}


def _warranty(wid, name, kind, bought, months, end, files=(), **fields):
    left = (date.fromisoformat(end) - date.fromisoformat(NOW[:10])).days
    length = (date.fromisoformat(end) - date.fromisoformat(bought)).days
    return {
        "id": wid, "name": name, "type": kind, "bought": bought, "months": months, "end": end, "remind": 60,
        "days_left": left, "percent": max(0, round(left / length * 100)), "files": list(files), "snoozed": None,
        "status": "expired" if left < 0 else "soon" if left <= 60 else "ok",
        "support": "", "invoice": "", "manual": "", **fields,
    }  # fmt: skip


# Phone numbers of the range kept for fiction, addresses of example.com.
WARRANTIES = [
    _warranty("w1", "Washing machine", "washer", "2024-12-13", 24, "2026-12-13", ["invoice"], support="+44 20 7946 0123", manual="https://example.com/manual"),
    _warranty("w2", "Fridge", "fridge", "2025-05-20", 24, "2027-05-20", ["invoice", "manual"], support="+44 20 7946 0124"),
    _warranty("w3", "Robot vacuum", "vacuum", "2025-10-28", 24, "2027-10-28", support="https://example.com/support", invoice="https://example.com/invoice", manual="https://example.com/manual"),
    _warranty("w4", "Water heater", "heater", "2023-08-10", 60, "2028-08-10", support="+44 20 7946 0125", manual="https://example.com/manual"),
    _warranty("w5", "Dishwasher", "dishwasher", "2024-02-03", 60, "2029-02-03", ["invoice"], support="+44 20 7946 0126", manual="https://example.com/manual"),
    _warranty("w6", "Television", "tv", "2024-11-04", 24, "2026-11-04", support="https://example.com/support"),
]  # fmt: skip

PANEL_STATE = {
    "version": "0.1.0",
    "items": ITEMS,
    "counts": counts(ITEMS),
    "tasks": [
        {"id": "t1", "name": "Descale the water heater", "every": 12, "unit": "months", "category": "home", "last_done": "2025-11-15"},
        {"id": "t2", "name": "Test the smoke detectors", "every": 1, "unit": "months", "category": "safety", "last_done": "2026-10-23"},
        {"id": "t3", "name": "Boiler and ventilation service", "every": 12, "unit": "months", "category": "home", "last_done": "2026-06-22"},
        {"id": "t4", "name": "Clean the gutters", "every": 6, "unit": "months", "category": "garden", "last_done": "2026-08-24"},
        {"id": "t7", "name": "Clean the solar panels", "every": 3, "unit": "level", "category": "home", "last_done": "2026-09-03",
         "source": "sensor.soiling_loss", "counter_unit": "%", "direction": "above", "icon": "mdi:solar-panel"},
        {"id": "t6", "name": "Car oil change", "every": 15000, "unit": "usage", "category": "vehicle", "last_done": "2026-06-02",
         "source": "sensor.car_mileage", "counter_unit": "km"},
    ],
    "history": [
        {"time": "2026-11-18T09:12:00+01:00", "item": "sensor.vacuum_side_brush_left", "name": "Side brush — Vacuum", "kind": "consumable", "by": "Alex"},
        {"time": "2026-11-12T18:40:00+01:00", "item": "task:t5", "name": "Clean the fridge water filter", "kind": "task", "by": "Sam"},
        {"time": "2026-11-05T10:03:00+01:00", "item": "sensor.printer_color_ink", "name": "Colour cartridge — Printer", "kind": "consumable", "by": "Alex"},
        {"time": "2026-10-23T08:30:00+02:00", "item": "task:t2", "name": "Test the smoke detectors", "kind": "task", "by": "Alex"},
        {"time": "2026-09-03T11:20:00+02:00", "item": "task:t7", "name": "Clean the solar panels", "kind": "task", "by": "Sam", "before": 5, "after": 1, "unit": "%"},
    ],
    "found": [
        {"entity_id": i["id"], "name": i["name"], "category": i["category"], "source": i["source"], "ignored": False}
        for i in ITEMS if i["kind"] == "consumable"
    ] + [{"entity_id": "sensor.vacuum_sensor_dirty_left", "name": "Sensors — Vacuum", "category": "vacuum", "source": "Roborock", "ignored": True}],
    "services": ["notify_hub.send", "notify.mobile_app_phone"],
    "warranties": WARRANTIES,
    "options": {"soon_days": 14, "soon_percent": 15, "reminder_time": "09:00", "notify_service": "notify_hub.send"},
}  # fmt: skip

# Card shots: (file stem, items) — something overdue, then all up to date.
CARD_SHOTS = [("card", ITEMS), ("card-ok", CALM)]
# panel-due, panel-warranties, panel-calendar, panel-history, panel-settings.
PANEL_SHOTS = ["due", "warranties", "calendar", "history", "settings"]


HA_CARD = """
// Every animation, the ones inside shadow roots too (document.getAnimations() leaves those out).
window.nhAnimations = (root = document) => [...root.getAnimations(),
  ...[...root.querySelectorAll("*")].filter((e) => e.shadowRoot).flatMap((e) => nhAnimations(e.shadowRoot))];
customElements.define("ha-icon", class extends HTMLElement {
  connectedCallback() { const d = (window.MT_ICONS || {})[this.getAttribute("icon")] || "";
    this.attachShadow({ mode: "open" }).innerHTML = `<style>:host{display:inline-flex;width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px)}svg{width:100%;height:100%;fill:currentColor}</style><svg viewBox="0 0 24 24"><path d="${d}"/></svg>`; }
});
customElements.define("ha-card", class extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: "open" }).innerHTML =
    "<style>:host{display:block;background:var(--card-background-color);border-radius:12px;" +
    "box-shadow:0 1px 3px rgba(0,0,0,.12);overflow:hidden}</style><slot></slot>"; }
});
"""


def page_html(theme, width):
    css = ";".join(f"{k}:{v}" for k, v in {**THEMES[theme], **COMMON}.items())
    return (
        f"<!doctype html><html><head><style>html,body{{margin:0;background:var(--primary-background-color);"
        f"font-family:Roboto,sans-serif;{css}}}#root{{width:{width}px;padding:16px;box-sizing:content-box}}</style>"
        f"</head><body><div id='root'></div><script>window.MT_ICONS = {json.dumps(ICONS)};{HA_CARD}</script></body></html>"
    )


def hass(theme, items=None):
    states = {}
    if items is not None:
        states["sensor.maintenance_overdue"] = {
            "state": str(counts(items)["overdue"]),
            "attributes": {"maintenance": True, "counts": counts(items), "items": items},
            "last_updated": NOW,
        }
    return {
        "states": states,
        "panels": {"home-maintenance": {}},
        "themes": {"darkMode": theme == "dark"},
        "locale": {"language": "en"},
        "language": "en",
    }


def save(src: Path, dest: Path):
    """Keep the old file when its pixels are the same."""
    if dest.exists() and dest.suffix == ".png":
        with Image.open(src) as a, Image.open(dest) as b:
            if a.size == b.size and not ImageChops.difference(a.convert("RGBA"), b.convert("RGBA")).getbbox(
                alpha_only=False
            ):
                return
    shutil.copyfile(src, dest)
    print("wrote", dest.relative_to(ROOT))


def fresh(page, html):
    """A new document and a new JavaScript realm for each shot: set_content alone keeps the previous script's
    globals and custom elements, so the panel bundle, which declares the same top-level names as the card bundle,
    failed to load after a card shot."""
    page.goto("about:blank")
    page.set_content(html)


def shoot_card(page, tmp, stem, recent, theme):
    fresh(page, page_html(theme, 460))
    page.add_script_tag(content=(FRONTEND / "maintenance-card.js").read_text())
    page.evaluate(
        """([h]) => { const c = document.createElement('maintenance-card'); c.setConfig({}); c.hass = h;
             document.getElementById('root').append(c); nhAnimations().forEach((a) => { a.pause(); a.currentTime = 0; }); }""",
        [hass(theme, recent)],
    )
    name = f"{stem}{'-dark' if theme == 'dark' else ''}.png"
    page.locator("#root").screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)


def shoot_panel(page, tmp, tab, theme):
    fresh(page, page_html(theme, 1100))
    page.add_script_tag(content=(FRONTEND / "maintenance-panel.js").read_text())
    page.evaluate(
        """async ([h, data, tab]) => { h.callWS = async () => data; const p = document.createElement('maintenance-panel'); p._tab = tab;
             document.getElementById('root').style.padding = '0'; document.getElementById('root').append(p);
             p.hass = h; await new Promise((r) => setTimeout(r, 50)); nhAnimations().forEach((a) => { a.pause(); a.currentTime = 0; }); }""",
        [hass(theme), PANEL_STATE, tab],
    )
    page.add_style_tag(content="maintenance-panel{display:block} #root{min-height:0}")
    page.evaluate("document.querySelector('maintenance-panel').shadowRoot.querySelector('.page').style.minHeight = '0'")
    name = f"panel-{tab}{'-dark' if theme == 'dark' else ''}.png"
    page.locator("#root").screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)


def shoot_warranty_form(page, tmp, theme):
    """The form of a warranty: panel-warranty-form."""
    fresh(page, page_html(theme, 1100))
    page.add_script_tag(content=(FRONTEND / "maintenance-panel.js").read_text())
    page.evaluate(
        """async ([h, data]) => { h.callWS = async () => data; const p = document.createElement('maintenance-panel'); p._tab = 'warranties';
             document.getElementById('root').style.padding = '16px'; document.getElementById('root').append(p);
             p.hass = h; await new Promise((r) => setTimeout(r, 50));
             p.shadowRoot.querySelector('.wcard [data-act=w-edit]').click(); }""",
        [hass(theme), PANEL_STATE],
    )
    name = f"panel-warranty-form{'-dark' if theme == 'dark' else ''}.png"
    page.locator("maintenance-panel .editor").screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)


def shoot_phone(page, tmp, theme, stem, choice):
    """On a phone, with the normal header and the tall one (Settings > Header on phones)."""
    page.set_viewport_size({"width": 390, "height": 520})
    fresh(page, page_html(theme, 390))
    page.add_script_tag(content=(FRONTEND / "maintenance-panel.js").read_text())
    page.evaluate(
        """async ([h, data]) => { h.callWS = async () => data; const p = document.createElement('maintenance-panel');
             document.getElementById('root').style.padding = '0'; document.getElementById('root').append(p);
             p.hass = h; await new Promise((r) => setTimeout(r, 50)); nhAnimations().forEach((a) => { a.pause(); a.currentTime = 0; }); }""",
        [hass(theme), {**PANEL_STATE, "options": {**PANEL_STATE["options"], "phone_header": choice}}],
    )
    name = f"{stem}{'-dark' if theme == 'dark' else ''}.png"
    page.screenshot(path=tmp / name, animations="disabled")
    save(tmp / name, OUT / name)
    page.set_viewport_size({"width": 1200, "height": 900})


def gif_overdue(page, tmp):
    """The wrench at work while something is overdue."""
    if not shutil.which(FFMPEG):
        print("ffmpeg missing: GIF skipped")
        return
    fresh(page, page_html("light", 460))
    page.add_script_tag(content=(FRONTEND / "maintenance-card.js").read_text())
    page.evaluate(
        """([h]) => { const c = document.createElement('maintenance-card'); c.setConfig({}); c.hass = h;
             document.getElementById('root').append(c); }""",
        [hass("light", ITEMS[:4])],
    )
    frames = tmp / "frames"
    frames.mkdir()
    for i in range(15):
        page.evaluate(
            """async (t) => { nhAnimations().forEach((a) => { a.pause(); a.currentTime = t; });
                 await new Promise((r) => setTimeout(r, 30)); }""",
            i * 100,
        )
        page.locator("#root").screenshot(path=frames / f"{i:03d}.png")
    gif = tmp / "card-overdue.gif"
    subprocess.run(
        [FFMPEG, "-loglevel", "error", "-y", "-framerate", "10", "-i", str(frames / "%03d.png"),
         "-vf", "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none", "-loop", "0", str(gif)],
        check=True,
    )  # fmt: skip
    dest = OUT / gif.name
    if not dest.exists() or _gif_frames(gif) != _gif_frames(dest):
        shutil.copyfile(gif, dest)
        print("wrote", dest.relative_to(ROOT))


def _gif_frames(path):
    with Image.open(path) as im:
        out = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            out.append(im.convert("RGBA").tobytes())
        return out


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir, sync_playwright() as pw:
        tmp = Path(tmpdir)
        # --disable-partial-raster: a repaint redraws whole tiles. With partial raster, only the changed area of a tile
        # is redrawn over its previous content, so anti-aliased edges depended on the frames drawn before (CI timing).
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None, args=["--disable-partial-raster"]
        )
        page = browser.new_page(viewport={"width": 1200, "height": 900}, device_scale_factor=2)
        page.clock.set_fixed_time(NOW)
        page.goto("about:blank")
        for theme in THEMES:
            for stem, recent in CARD_SHOTS:
                shoot_card(page, tmp, stem, recent, theme)
            for tab in PANEL_SHOTS:
                shoot_panel(page, tmp, tab, theme)
            shoot_warranty_form(page, tmp, theme)
            for stem, choice in (("phone", "normal"), ("phone-tall", "tall")):
                shoot_phone(page, tmp, theme, stem, choice)
        gif_overdue(page, tmp)
        browser.close()
    print(json.dumps(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
