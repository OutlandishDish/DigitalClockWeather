import json
import math
import threading
from datetime import datetime
from urllib.error import URLError
from urllib.request import Request, urlopen

import tkinter as tk
from tkinter import font


class DigitalClockWeatherApp:
	def __init__(self, root: tk.Tk) -> None:
		self.root = root
		self.root.title("Instrument Clock")
		self.root.minsize(760, 520)
		self.root.geometry("1080x700")

		self.panel_bg = "#0A2F6B"
		self.face_bg = "#0A1220"
		self.face_inner = "#05090F"
		self.accent_red = "#FF2B2B"
		self.text_soft = "#C6D7EF"
		self.tick_color = "#7EA1D6"

		self.temperature_value = None
		self.humidity_value = None
		self.wind_speed_value = None
		self.wind_direction_degrees = None

		self.city_label_var = tk.StringVar(value="Location: Loading...")
		self.time_var = tk.StringVar(value="--:--:--")
		self.date_var = tk.StringVar(value="----/--/--")
		self.temp_var = tk.StringVar(value="Temperature: --")
		self.humidity_var = tk.StringVar(value="Humidity: --")
		self.wind_var = tk.StringVar(value="Wind: --")
		self.status_var = tk.StringVar(value="Updating weather...")

		self._build_ui()

		self.update_clock()
		self.schedule_weather_refresh(initial=True)

	def _build_ui(self) -> None:
		self.root.configure(bg=self.panel_bg)
		self.root.grid_columnconfigure(0, weight=1)
		self.root.grid_rowconfigure(0, weight=1)

		container = tk.Frame(self.root, padx=18, pady=18, bg=self.panel_bg)
		container.grid(sticky="nsew")
		container.grid_columnconfigure(0, weight=1)
		container.grid_rowconfigure(0, weight=2)
		container.grid_rowconfigure(1, weight=3)

		self.clock_font = font.Font(family="Consolas", size=86, weight="bold")
		self.date_font = font.Font(family="Segoe UI", size=22, weight="bold")
		self.meta_font = font.Font(family="Segoe UI", size=12)

		clock_shell = tk.Frame(
			container,
			bg=self.face_bg,
			highlightthickness=2,
			highlightbackground="#1A3B74",
			padx=14,
			pady=12,
		)
		clock_shell.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
		clock_shell.grid_columnconfigure(0, weight=1)

		clock_face = tk.Frame(clock_shell, bg=self.face_inner, padx=12, pady=10)
		clock_face.grid(row=0, column=0, sticky="nsew")
		clock_face.grid_columnconfigure(0, weight=1)

		tk.Label(
			clock_face,
			text="DIGITAL CHRONOMETER",
			fg="#78A1DA",
			bg=self.face_inner,
			font=self.meta_font,
		).grid(row=0, column=0, sticky="n", pady=(2, 4))

		tk.Label(
			clock_face,
			textvariable=self.time_var,
			fg=self.accent_red,
			bg=self.face_inner,
			font=self.clock_font,
		).grid(row=1, column=0, sticky="n", pady=(0, 2))

		tk.Label(
			clock_face,
			textvariable=self.date_var,
			fg=self.accent_red,
			bg=self.face_inner,
			font=self.date_font,
		).grid(row=2, column=0, sticky="n", pady=(0, 8))

		tk.Label(
			clock_face,
			textvariable=self.city_label_var,
			anchor="center",
			fg=self.text_soft,
			bg=self.face_inner,
			font=self.meta_font,
		).grid(row=3, column=0, sticky="ew", pady=(2, 2))

		tk.Label(
			clock_face,
			textvariable=self.status_var,
			anchor="center",
			fg="#8AA7D0",
			bg=self.face_inner,
			font=self.meta_font,
		).grid(row=4, column=0, sticky="ew", pady=(0, 2))

		dials_frame = tk.Frame(container, bg=self.panel_bg)
		dials_frame.grid(row=1, column=0, sticky="nsew")
		dials_frame.grid_columnconfigure(0, weight=1)
		dials_frame.grid_columnconfigure(1, weight=1)
		dials_frame.grid_columnconfigure(2, weight=1)
		dials_frame.grid_rowconfigure(0, weight=1)

		self.temp_dial = tk.Canvas(
			dials_frame,
			highlightthickness=0,
			bg=self.panel_bg,
		)
		self.temp_dial.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

		self.humidity_dial = tk.Canvas(
			dials_frame,
			highlightthickness=0,
			bg=self.panel_bg,
		)
		self.humidity_dial.grid(row=0, column=1, sticky="nsew", padx=4)

		self.wind_dial = tk.Canvas(
			dials_frame,
			highlightthickness=0,
			bg=self.panel_bg,
		)
		self.wind_dial.grid(row=0, column=2, sticky="nsew", padx=(8, 0))

		# Scale fonts and redraw dials for responsive layout.
		self.root.bind("<Configure>", self.on_resize)
		self.root.after(50, self._render_all_dials)

	def on_resize(self, event: tk.Event) -> None:
		if event.widget is not self.root:
			return
		clock_size = max(36, min(116, event.width // 11))
		date_size = max(12, min(28, event.width // 42))
		self.clock_font.configure(size=clock_size)
		self.date_font.configure(size=date_size)
		self._render_all_dials()

	def update_clock(self) -> None:
		now = datetime.now()
		self.time_var.set(now.strftime("%H:%M:%S"))
		self.date_var.set(now.strftime("%A, %d %B %Y"))
		self.root.after(1000, self.update_clock)

	@staticmethod
	def _wind_direction_from_degrees(degrees: float) -> str:
		directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
		index = int((degrees + 22.5) // 45) % 8
		return directions[index]

	@staticmethod
	def _direction_text_to_degrees(direction: str) -> float | None:
		mapping = {
			"N": 0,
			"NNE": 22.5,
			"NE": 45,
			"ENE": 67.5,
			"E": 90,
			"ESE": 112.5,
			"SE": 135,
			"SSE": 157.5,
			"S": 180,
			"SSW": 202.5,
			"SW": 225,
			"WSW": 247.5,
			"W": 270,
			"WNW": 292.5,
			"NW": 315,
			"NNW": 337.5,
		}
		return mapping.get(direction.upper())

	@staticmethod
	def _to_float(value) -> float | None:
		if value is None:
			return None
		try:
			return float(value)
		except (TypeError, ValueError):
			return None

	def _draw_common_dial_base(self, canvas: tk.Canvas, title: str) -> tuple[float, float, float]:
		canvas.delete("all")
		w = max(canvas.winfo_width(), 120)
		h = max(canvas.winfo_height(), 120)
		size = min(w, h)
		cx = w / 2
		cy = h / 2
		radius = size * 0.42

		canvas.create_oval(
			cx - radius,
			cy - radius,
			cx + radius,
			cy + radius,
			fill=self.face_bg,
			outline="#1A3B74",
			width=2,
		)
		canvas.create_oval(
			cx - radius * 0.88,
			cy - radius * 0.88,
			cx + radius * 0.88,
			cy + radius * 0.88,
			fill=self.face_inner,
			outline="#11305F",
			width=1,
		)
		canvas.create_text(
			cx,
			cy - radius * 0.60,
			text=title,
			fill=self.text_soft,
			font=("Segoe UI", max(8, int(radius * 0.14)), "bold"),
		)
		return cx, cy, radius

	def _draw_value_dial(
		self,
		canvas: tk.Canvas,
		title: str,
		value: float | None,
		min_value: float,
		max_value: float,
		unit: str,
		needle_color: str,
	) -> None:
		cx, cy, radius = self._draw_common_dial_base(canvas, title)

		for tick in range(0, 11):
			ratio = tick / 10
			angle = math.radians(225 - (270 * ratio))
			inner = radius * 0.58
			outer = radius * 0.73
			x1 = cx + inner * math.cos(angle)
			y1 = cy - inner * math.sin(angle)
			x2 = cx + outer * math.cos(angle)
			y2 = cy - outer * math.sin(angle)
			canvas.create_line(x1, y1, x2, y2, fill=self.tick_color, width=2)

		canvas.create_arc(
			cx - radius * 0.74,
			cy - radius * 0.74,
			cx + radius * 0.74,
			cy + radius * 0.74,
			start=225,
			extent=-270,
			style="arc",
			outline="#335F99",
			width=3,
		)

		if value is not None:
			clamped = max(min_value, min(max_value, value))
			ratio = (clamped - min_value) / (max_value - min_value)
			angle = math.radians(225 - (270 * ratio))
			needle_length = radius * 0.56
			nx = cx + needle_length * math.cos(angle)
			ny = cy - needle_length * math.sin(angle)
			canvas.create_line(cx, cy, nx, ny, fill=needle_color, width=3)
			canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill=needle_color, outline="")
			value_text = f"{value:.1f} {unit}" if unit else f"{value:.1f}"
		else:
			value_text = "--"

		canvas.create_text(
			cx,
			cy + radius * 0.28,
			text=value_text,
			fill="#F0F6FF",
			font=("Consolas", max(9, int(radius * 0.16)), "bold"),
		)

	def _draw_wind_dial(self, canvas: tk.Canvas, speed: float | None, direction_degrees: float | None) -> None:
		cx, cy, radius = self._draw_common_dial_base(canvas, "WIND")

		compass_marks = [("N", 0), ("E", 90), ("S", 180), ("W", 270)]
		for label, deg in compass_marks:
			angle = math.radians(90 - deg)
			tx = cx + (radius * 0.72) * math.cos(angle)
			ty = cy - (radius * 0.72) * math.sin(angle)
			canvas.create_text(
				tx,
				ty,
				text=label,
				fill=self.tick_color,
				font=("Segoe UI", max(8, int(radius * 0.12)), "bold"),
			)

		canvas.create_oval(
			cx - radius * 0.60,
			cy - radius * 0.60,
			cx + radius * 0.60,
			cy + radius * 0.60,
			outline="#335F99",
			width=2,
		)

		if direction_degrees is not None:
			angle = math.radians(90 - direction_degrees)
			needle = radius * 0.50
			x2 = cx + needle * math.cos(angle)
			y2 = cy - needle * math.sin(angle)
			canvas.create_line(cx, cy, x2, y2, fill="#F2A541", width=3)
			canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#F2A541", outline="")

		speed_text = f"{speed:.1f} km/h" if speed is not None else "--"
		dir_text = (
			self._wind_direction_from_degrees(direction_degrees)
			if direction_degrees is not None
			else "--"
		)
		canvas.create_text(
			cx,
			cy + radius * 0.28,
			text=speed_text,
			fill="#F0F6FF",
			font=("Consolas", max(9, int(radius * 0.16)), "bold"),
		)
		canvas.create_text(
			cx,
			cy + radius * 0.45,
			text=f"Dir {dir_text}",
			fill=self.text_soft,
			font=("Segoe UI", max(8, int(radius * 0.12))),
		)

	def _render_all_dials(self) -> None:
		self._draw_value_dial(
			self.temp_dial,
			"TEMP",
			self.temperature_value,
			-10,
			50,
			"C",
			"#FF5D5D",
		)
		self._draw_value_dial(
			self.humidity_dial,
			"HUMIDITY",
			self.humidity_value,
			0,
			100,
			"%",
			"#7ED957",
		)
		self._draw_wind_dial(self.wind_dial, self.wind_speed_value, self.wind_direction_degrees)

	@staticmethod
	def _fetch_json(url: str, timeout: int = 10) -> dict:
		request = Request(
			url,
			headers={
				"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DigitalClockWeather/1.0",
				"Accept": "application/json",
			},
		)
		with urlopen(request, timeout=timeout) as response:
			return json.loads(response.read().decode("utf-8"))

	def _get_location_with_fallback(self) -> tuple[float, float, str, str]:
		last_error = "unknown error"

		# Try multiple providers so weather still loads if one API is blocked.
		providers = [
			("https://ipapi.co/json/", "ipapi"),
			("https://ipwho.is/", "ipwho"),
		]

		for url, provider in providers:
			try:
				location_data = self._fetch_json(url, timeout=8)

				if provider == "ipapi":
					latitude = location_data.get("latitude")
					longitude = location_data.get("longitude")
					city = location_data.get("city", "Unknown")
					country = location_data.get("country_name", "")
				else:
					if location_data.get("success") is False:
						raise ValueError(location_data.get("message", "ipwho lookup failed"))
					latitude = location_data.get("latitude")
					longitude = location_data.get("longitude")
					city = location_data.get("city", "Unknown")
					country = location_data.get("country", "")

				if latitude is None or longitude is None:
					raise ValueError("missing coordinates")

				return float(latitude), float(longitude), city, country
			except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
				last_error = f"{provider}: {exc}"

		raise ValueError(f"Could not determine location ({last_error})")

	def schedule_weather_refresh(self, initial: bool = False) -> None:
		if not initial:
			self.status_var.set("Updating weather...")

		thread = threading.Thread(target=self.fetch_weather_data, daemon=True)
		thread.start()

		# Refresh weather every 10 minutes.
		self.root.after(10 * 60 * 1000, self.schedule_weather_refresh)

	def fetch_weather_data(self) -> None:
		primary_error = None
		try:
			latitude, longitude, city, country = self._get_location_with_fallback()

			weather_url = (
				"https://api.open-meteo.com/v1/forecast?"
				f"latitude={latitude}&longitude={longitude}"
				"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m"
			)

			weather_data = self._fetch_json(weather_url, timeout=10)

			current = weather_data.get("current", {})
			units = weather_data.get("current_units", {})

			temperature = current.get("temperature_2m")
			humidity = current.get("relative_humidity_2m")
			wind_speed = current.get("wind_speed_10m")
			wind_direction_deg = current.get("wind_direction_10m")

			temp_unit = units.get("temperature_2m", "deg")
			humidity_unit = units.get("relative_humidity_2m", "%")
			wind_unit = units.get("wind_speed_10m", "km/h")

			wind_dir_text = (
				self._wind_direction_from_degrees(float(wind_direction_deg))
				if wind_direction_deg is not None
				else "--"
			)

			city_text = f"Location: {city}, {country}" if country else f"Location: {city}"
			temp_text = (
				f"Temperature: {temperature:.1f} {temp_unit}"
				if isinstance(temperature, (int, float))
				else "Temperature: --"
			)
			humidity_text = (
				f"Humidity: {humidity} {humidity_unit}"
				if humidity is not None
				else "Humidity: --"
			)
			wind_text = (
				f"Wind: {wind_speed} {wind_unit} ({wind_dir_text})"
				if wind_speed is not None
				else "Wind: --"
			)

			temperature_num = self._to_float(temperature)
			humidity_num = self._to_float(humidity)
			wind_speed_num = self._to_float(wind_speed)
			wind_degrees_num = self._to_float(wind_direction_deg)

			self.root.after(
				0,
				lambda: self._apply_weather_ui(
					city_text,
					temp_text,
					humidity_text,
					wind_text,
					"Last update: " + datetime.now().strftime("%H:%M:%S"),
					temperature_num,
					humidity_num,
					wind_speed_num,
					wind_degrees_num,
				),
			)
		except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
			primary_error = exc

		# Backup provider that works directly by IP and avoids separate location lookup.
		try:
			wttr_data = self._fetch_json("https://wttr.in/?format=j1", timeout=12)
			current = (wttr_data.get("current_condition") or [{}])[0]
			nearest = (wttr_data.get("nearest_area") or [{}])[0]

			area = (nearest.get("areaName") or [{"value": "Unknown"}])[0].get("value", "Unknown")
			country = (nearest.get("country") or [{"value": ""}])[0].get("value", "")

			temperature = current.get("temp_C")
			humidity = current.get("humidity")
			wind_speed = current.get("windspeedKmph")
			wind_dir = current.get("winddir16Point", "--")
			wind_deg = self._direction_text_to_degrees(wind_dir)

			city_text = f"Location: {area}, {country}" if country else f"Location: {area}"
			temp_text = f"Temperature: {temperature} degC" if temperature is not None else "Temperature: --"
			humidity_text = f"Humidity: {humidity} %" if humidity is not None else "Humidity: --"
			wind_text = (
				f"Wind: {wind_speed} km/h ({wind_dir})"
				if wind_speed is not None
				else "Wind: --"
			)

			self.root.after(
				0,
				lambda: self._apply_weather_ui(
					city_text,
					temp_text,
					humidity_text,
					wind_text,
					"Last update (backup): " + datetime.now().strftime("%H:%M:%S"),
					self._to_float(temperature),
					self._to_float(humidity),
					self._to_float(wind_speed),
					wind_deg,
				),
			)
		except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as backup_exc:
			error_text = f"Weather update failed: {primary_error}; backup failed: {backup_exc}"
			self.root.after(
				0,
				lambda message=error_text: self._apply_weather_ui(
					"Location: Unavailable",
					"Temperature: --",
					"Humidity: --",
					"Wind: --",
					message,
					None,
					None,
					None,
					None,
				),
			)

	def _apply_weather_ui(
		self,
		city_text: str,
		temp_text: str,
		humidity_text: str,
		wind_text: str,
		status_text: str,
		temperature_value: float | None,
		humidity_value: float | None,
		wind_speed_value: float | None,
		wind_direction_degrees: float | None,
	) -> None:
		self.city_label_var.set(city_text)
		self.temp_var.set(temp_text)
		self.humidity_var.set(humidity_text)
		self.wind_var.set(wind_text)
		self.status_var.set(status_text)
		self.temperature_value = temperature_value
		self.humidity_value = humidity_value
		self.wind_speed_value = wind_speed_value
		self.wind_direction_degrees = wind_direction_degrees
		self._render_all_dials()


def main() -> None:
	root = tk.Tk()
	app = DigitalClockWeatherApp(root)
	root.mainloop()


if __name__ == "__main__":
	main()
