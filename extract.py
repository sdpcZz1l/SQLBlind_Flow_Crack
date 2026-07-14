import pyshark
from pyshark.capture.capture import TSharkCrashException
from urllib.parse import unquote_plus
import asyncio

def _clean(value):
    return unquote_plus(str(value)).replace(" ", "")

def _field(layer, name):
    try:
        return getattr(layer, name)
    except Exception:
        return ""

def _request_payload(packet):
    if 'HTTP' not in packet:
        return ""
    http = packet.http
    if not _field(http, 'request_method'):
        return ""
    parts = [
        _field(http, 'request_full_uri'),
        _field(http, 'request_uri'),
        _field(http, 'file_data'),
    ]
    return _clean("&".join(str(part) for part in parts if part))

def _safe_close(capture):
    try:
        capture.close()
    except TSharkCrashException:
        try:
            capture._running_processes.clear()
        except Exception:
            pass
    except Exception:
        pass

def judgtype(pcap_file):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    #判断时间盲注 or Bool盲注(= or <>);只对GET类型有效
    ty = 255
    packets = pyshark.FileCapture(pcap_file, display_filter='http')
    try:
        for packet in packets:
            try:
                if('HTTP' in packet and _field(packet.http, 'request_method')):
                    chat = _request_payload(packet)
                    if("sleep(" in chat):
                        ty = 0
                        break
                    elif("1,1)" in chat):
                        ty = 1
                        break
                    else:
                        pass
            except:
                continue
    except TSharkCrashException:
        pass
    finally:
        _safe_close(packets)
    return ty

def extract(pcap_file, ty=255):
    packets = pyshark.FileCapture(pcap_file, display_filter='http')
    last_request = ""
    with open("data.txt",'w') as f:
        try:
            for packet in packets:
                try:
                    if ('HTTP' not in packet):
                        continue

                    request = _request_payload(packet)
                    if request:
                        last_request = request
                        if ty == 0:
                            f.write(str(packet.sniff_timestamp) + 'LENGTH' + request + 'END' + '\n')
                        continue

                    if ty == 0:
                        continue

                    if last_request:
                        length = len(str(packet.http.file_data))
                        f.write(str(length)+'LENGTH'+last_request+'END'+'\n')
                except:
                    continue
        except TSharkCrashException:
            pass
        finally:
            _safe_close(packets)
