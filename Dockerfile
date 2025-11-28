FROM python:3.9

WORKDIR /app

COPY requirements.txt requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# پورت استاندارد هاگینگ فیس
EXPOSE 7860

CMD ["python", "main.py"]
