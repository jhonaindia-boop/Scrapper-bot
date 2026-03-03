from telethon import TelegramClient, events
from telethon.tl.custom import Button
import re
import random
import asyncio
import requests
import json
import os
import time
import sys
from datetime import datetime
from hashlib import md5

# ============ TU CONFIGURACIÓN ============
TOKEN = "8302866477:AAFF_FfEYUYVYsAD-vdAdbXzz_l7ZMJPiUc"
API_ID = 21367266
API_HASH = "6eb477e764690166d2720f2b2840c44f"
ID_CHANNEL = -1003633006371

# ============ DETECTAR SISTEMA ============
def get_base_dir():
    if 'ANDROID_ROOT' in os.environ or 'com.termux' in os.environ.get('PREFIX', ''):
        return '/storage/emulated/0/Download/Telegram/barbel'
    else:
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'barbel_data')

BASE_DIR = get_base_dir()
os.makedirs(BASE_DIR, exist_ok=True)

IMAGE_PATH = os.path.join(BASE_DIR, 'img.jpg')
DATA_FILE = os.path.join(BASE_DIR, 'cards_info.txt')
SESSION_FILE = os.path.join(BASE_DIR, 'barbel23.session')

# ============ INICIAR CLIENTE ============
client = TelegramClient(SESSION_FILE, API_ID, API_HASH)
client.parse_mode = 'html'

# ============ EXPRESIONES REGULARES ============
CARD_REGEX = re.compile(r'(\d{16})\s*[|\s]+\s*(\d{1,2})\s*[|\s]+\s*(\d{2,4})\s*[|\s]+\s*(\d{3,4})')

# ============ VALIDACIONES ============
def luhn_check(card):
    card = re.sub(r'\D', '', str(card))
    if len(card) != 16:
        return False
    suma = 0
    doble = False
    for i in range(len(card)-1, -1, -1):
        d = int(card[i])
        if doble:
            d *= 2
            if d > 9:
                d -= 9
        suma += d
        doble = not doble
    return suma % 10 == 0

def fecha_valida(mm, yy):
    try:
        ahora = datetime.now()
        mm = mm.zfill(2)
        yy = yy[-2:]
        mes = int(mm)
        anio = int(yy)
        anio_act = int(str(ahora.year)[-2:])
        mes_act = ahora.month
        if anio < anio_act:
            return False
        if anio == anio_act and mes < mes_act:
            return False
        if not 1 <= mes <= 12:
            return False
        return True
    except:
        return False

def verificar_duplicado(cc):
    if not os.path.exists(DATA_FILE):
        return False
    hash_cc = md5(cc.encode()).hexdigest()[:16]
    with open(DATA_FILE, 'r') as f:
        return hash_cc in f.read()

def guardar_tarjeta(tarj):
    hash_tarj = md5(tarj.encode()).hexdigest()[:16]
    with open(DATA_FILE, 'a') as f:
        f.write(hash_tarj + '\n')

# ============ INFO BIN ============
def info_bin(bin6):
    cache_file = os.path.join(BASE_DIR, f'cache_{bin6}.json')
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
                if data['timestamp'] > time.time() - 604800:
                    return data['info']
        except:
            pass
    
    info = {
        'bank': 'N/A',
        'brand': 'N/A',
        'country': 'N/A',
        'flag': '🏳️',
        'type': 'N/A',
        'level': 'CLASSIC'
    }
    
    try:
        r = requests.get(f'https://bins.antipublic.cc/bins/{bin6}', timeout=3)
        if r.status_code == 200:
            data = r.json()
            info = {
                'bank': data.get('bank', 'N/A')[:30],
                'brand': data.get('brand', 'N/A'),
                'country': data.get('country_name', 'N/A'),
                'flag': data.get('country_flag', '🏳️'),
                'type': data.get('type', 'N/A'),
                'level': data.get('level', 'CLASSIC')
            }
    except:
        pass
    
    try:
        with open(cache_file, 'w') as f:
            json.dump({'timestamp': time.time(), 'info': info}, f)
    except:
        pass
    
    return info

# ============ GENERAR EXTRAS - FORMATO EXACTO ============
def generar_extras(bin6, cantidad=5):
    """
    Genera extras con formato EXACTO:
    528839760163xxxx|12|26|rnd
    """
    extras = []
    meses = ['01','02','03','04','05','06','07','08','09','10','11','12']
    anios = ['25','26','27','28','29','30']
    
    for _ in range(cantidad):
        # Generar 10 dígitos aleatorios después del BIN
        rand_digits = ''.join([str(random.randint(0, 9)) for _ in range(10)])
        # Tarjeta completa: BIN + 10 dígitos
        tarjeta_completa = f"{bin6}{rand_digits}"
        
        # SOLO primeros 12 dígitos + xxxx
        tarjeta_extra = f"{tarjeta_completa[:12]}xxxx"
        
        mes = random.choice(meses)
        anio = random.choice(anios)
        
        # Formato EXACTO: 528839760163xxxx|12|26|rnd
        extras.append(f"<code>{tarjeta_extra}|{mes}|{anio}|rnd</code>")
    
    return '\n'.join(extras)

# ============ ENVIAR MENSAJE ============
async def enviar_mensaje(mensaje):
    try:
        buttons = [[Button.url('𝐑𝐄𝐅𝐄𝐑𝐄𝐍𝐂𝐈𝐀𝐒 𝐀𝐐𝐔𝐈', 'https://t.me/refekirito')]]
        if os.path.exists(IMAGE_PATH):
            await client.send_file(ID_CHANNEL, IMAGE_PATH, caption=mensaje, buttons=buttons, parse_mode='html')
        else:
            await client.send_message(ID_CHANNEL, mensaje, buttons=buttons, parse_mode='html')
        return True
    except Exception as e:
        print(f'❌ Error al enviar: {e}')
        return False

# ============ CONTROL ============
ultima_tarjeta = None
ultimo_tiempo = 0

# ============ MANEJADOR PRINCIPAL ============
@client.on(events.NewMessage)
async def handler(event):
    global ultima_tarjeta, ultimo_tiempo
    
    try:
        if event.chat_id == ID_CHANNEL:
            return
        
        text = event.raw_text
        if not text:
            return
        
        match = CARD_REGEX.search(text)
        if not match:
            return
        
        cc, mm, yy, cvv = match.groups()
        
        # Limpiar datos
        cc = re.sub(r'\D', '', cc)
        mm = mm.zfill(2)
        yy = yy[-2:]
        cvv = re.sub(r'\D', '', cvv)
        
        # Validaciones
        if len(cc) != 16:
            return
        if not luhn_check(cc):
            print(f'❌ Luhn: {cc[:8]}...')
            return
        if not fecha_valida(mm, yy):
            print(f'❌ Fecha: {mm}/{yy}')
            return
        if len(cvv) not in [3,4]:
            return
        
        tarjeta = f'{cc}|{mm}|{yy}|{cvv}'
        bin_num = cc[:6]
        
        # Control de duplicados
        if tarjeta == ultima_tarjeta and time.time() - ultimo_tiempo < 60:
            print('⚠️ Repetida')
            return
        
        if verificar_duplicado(tarjeta):
            print(f'⚠️ Duplicada: {cc[:8]}...')
            return
        
        # TARJETA VÁLIDA
        print(f'✅ VÁLIDA: {cc[:8]}...{cc[-4:]}')
        
        # Guardar
        guardar_tarjeta(tarjeta)
        
        # Actualizar control
        ultima_tarjeta = tarjeta
        ultimo_tiempo = time.time()
        
        # Info BIN
        bin_data = info_bin(bin_num)
        
        # ============ GENERAR 5 EXTRAS CON MISMO BIN ============
        extras = generar_extras(bin_num, cantidad=5)
        
        # ============ FORMATO DE MENSAJE EXACTO ============
        mensaje = f'''
<b>SCRAPPER YOUTUBE 2.2➜</b> <b>#BIN{bin_num}</b>
<b>────────────────</b>
<b>𝗖𝗖:</b> <code>{cc}|{mm}|{yy}|20{yy}</code>
<b>𝗜𝗡𝗙𝗢:</b> <code>{bin_data["brand"]} - {bin_data["type"]} - {bin_data["level"]}</code>
<b>𝗕𝗔𝗡𝗞:</b> <code>{bin_data["bank"]}</code>
<b>𝗖𝗢𝗨𝗡𝗧𝗥𝗬:</b> <code>{bin_data["country"]} {bin_data["flag"]}</code>
<b>────────────</b>
<b>𝗘𝗫𝗧𝗥𝗔 ➜</b>
{extras}
'''
        
        # Enviar
        if await enviar_mensaje(mensaje):
            print(f'📤 Enviado: {cc[:8]}...{cc[-4:]}')
        
        # Esperar
        await asyncio.sleep(random.uniform(3, 7))
        
    except Exception as e:
        print(f'❌ Error: {e}')

# ============ MAIN ============
async def main():
    sistema = "TERMUX" if 'ANDROID_ROOT' in os.environ else "PC"
    
    print('\n' + '='*50)
    print('  🔰 SCRAPPER KIRITO 2.2 - FORMATO EXACTO')
    print('='*50)
    print(f'💻 Sistema: {sistema}')
    print(f'📁 Ruta: {BASE_DIR}')
    print(f'📤 Canal: {ID_CHANNEL}')
    print('✅ Luhn: CORRECTO')
    print('✅ Extras: 5 tarjetas')
    print('✅ Formato: EXACTO')
    print('='*50 + '\n')
    
    await client.start()
    print('✅ Cliente conectado')
    print('📡 Escuchando mensajes...\n')
    
    await client.run_until_disconnected()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('\n🛑 Bot detenido')
    except Exception as e:
        print(f'❌ Error: {e}')