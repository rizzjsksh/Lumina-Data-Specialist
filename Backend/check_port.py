import socket
import time
time.sleep(1)
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(2)
try:
    result = s.connect_ex(('localhost', 8000))
    print('Port 8000: ' + ('OPEN' if result == 0 else 'CLOSED') + ' (code=' + str(result) + ')')
except Exception as e:
    print('Error: ' + str(e))
finally:
    s.close()