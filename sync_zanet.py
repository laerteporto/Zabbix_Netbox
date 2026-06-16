#!/usr/bin/env python3

import requests
import configparser
import logging
import urllib3
import os

urllib3.disable_warnings()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.ini")

config = configparser.ConfigParser()

if not config.read(CONFIG_FILE):
    raise FileNotFoundError(
        f"Arquivo de configuração não encontrado: {CONFIG_FILE}"
    )

ZABBIX_URL = config["ZABBIX"]["url"]
ZABBIX_TOKEN = config["ZABBIX"]["token"]

NETBOX_URL = config["NETBOX"]["url"]
NETBOX_TOKEN = config["NETBOX"]["token"]

PREFIX = config["DEFAULT"]["prefix"]

os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

logging.basicConfig(
    filename=os.path.join(BASE_DIR, "logs", "sync.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)


def netbox_headers():
    return {
        "Authorization": f"Token {NETBOX_TOKEN}",
        "Content-Type": "application/json"
    }


def get_site_id(slug):
    r = requests.get(
        f"{NETBOX_URL}/api/dcim/sites/?slug={slug}",
        headers=netbox_headers(),
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]["id"]
    raise Exception(f"Site não encontrado: {slug}")


def get_role_id(slug):
    r = requests.get(
        f"{NETBOX_URL}/api/dcim/device-roles/?slug={slug}",
        headers=netbox_headers(),
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]["id"]
    raise Exception(f"Role não encontrado: {slug}")


def get_device_type_id(slug):
    r = requests.get(
        f"{NETBOX_URL}/api/dcim/device-types/?slug={slug}",
        headers=netbox_headers(),
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]["id"]
    raise Exception(f"Device Type não encontrado: {slug}")


# Funções dinâmicas para escolher site, role e device type
def resolve_site_id(hostname):
    if "goiania" in hostname.lower():
        return get_site_id("home")
    elif "sp" in hostname.lower():
        return get_site_id("datacenter-sp")
    else:
        return get_site_id("home")  # fallback padrão


def resolve_role_id(hostname):
    if "wifi" in hostname.lower():
        return get_role_id("linq")
    else:
        return get_role_id("so")


def resolve_device_type_id(hostname):
    if "win" in hostname.lower():
        return get_device_type_id("windows-11")
    elif "linux" in hostname.lower():
        return get_device_type_id("opensource")
    elif "ax2" in hostname.lower():
        return get_device_type_id("huawei-wifi-ax2")
    else:
        return get_device_type_id("windowserver")


def zabbix_hosts():
    payload = {
        "jsonrpc": "2.0",
        "method": "host.get",
        "params": {
            "output": ["hostid", "host", "name"],
            "selectInterfaces": ["ip"]
        },
        "id": 1
    }

    r = requests.post(
        ZABBIX_URL,
        headers={
            "Authorization": f"Bearer {ZABBIX_TOKEN}",
            "Content-Type": "application/json-rpc"
        },
        json=payload,
        verify=False
    )

    data = r.json()

    if "error" in data:
        raise Exception(data["error"])

    return data["result"]


def get_device(name):
    r = requests.get(
        f"{NETBOX_URL}/api/dcim/devices/?name={name}",
        headers={"Authorization": f"Token {NETBOX_TOKEN}"},
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]
    return None


def create_device(name, hostid):
    payload = {
        "name": name,
        "device_type": resolve_device_type_id(name),
        "role": resolve_role_id(name),
        "site": resolve_site_id(name),
        "status": "active",
        "comments": f"Origem: Zabbix\nHostID: {hostid}"
    }

    r = requests.post(
        f"{NETBOX_URL}/api/dcim/devices/",
        headers=netbox_headers(),
        json=payload,
        verify=False
    )

    if r.status_code not in [200, 201]:
        raise Exception(
            f"Erro ao criar device: {r.text}"
        )

    return r.json()


def get_interface(device_id):
    r = requests.get(
        f"{NETBOX_URL}/api/dcim/interfaces/?device_id={device_id}&name=eth0",
        headers={"Authorization": f"Token {NETBOX_TOKEN}"},
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]
    return None


def create_interface(device_id):
    payload = {
        "device": device_id,
        "name": "eth0",
        "type": "1000base-t"
    }

    r = requests.post(
        f"{NETBOX_URL}/api/dcim/interfaces/",
        headers=netbox_headers(),
        json=payload,
        verify=False
    )

    if r.status_code not in [200, 201]:
        raise Exception(
            f"Erro ao criar interface: {r.text}"
        )

    return r.json()


def get_ip(ip):
    r = requests.get(
        f"{NETBOX_URL}/api/ipam/ip-addresses/?address={ip}{PREFIX}",
        headers={"Authorization": f"Token {NETBOX_TOKEN}"},
        verify=False
    )
    data = r.json()
    if data["count"] > 0:
        return data["results"][0]
    return None


def create_ip(interface_id, ip):
    payload = {
        "address": f"{ip}{PREFIX}",
        "status": "active",
        "assigned_object_type": "dcim.interface",
        "assigned_object_id": interface_id
    }

    r = requests.post(
        f"{NETBOX_URL}/api/ipam/ip-addresses/",
        headers=netbox_headers(),
        json=payload,
        verify=False
    )

    if r.status_code not in [200, 201]:
        raise Exception(
            f"Erro ao criar IP: {r.text}"
        )

    return r.json()


def update_ip(ip_id, interface_id):
    payload = {
        "assigned_object_type": "dcim.interface",
        "assigned_object_id": interface_id
    }

    r = requests.patch(
        f"{NETBOX_URL}/api/ipam/ip-addresses/{ip_id}/",
        headers=netbox_headers(),
        json=payload,
        verify=False
    )

    if r.status_code not in [200, 201, 204]:
        raise Exception(
            f"Erro ao atualizar IP: {r.text}"
        )


def set_primary_ip(device_id, ip_id):
    r = requests.patch(
        f"{NETBOX_URL}/api/dcim/devices/{device_id}/",
        headers=netbox_headers(),
        json={"primary_ip4": ip_id},
        verify=False
    )

    if r.status_code not in [200, 201]:
        raise Exception(
            f"Erro ao definir Primary IP: {r.text}"
        )


def main():
    hosts = zabbix_hosts()

    for host in hosts:
        hostname = host["host"]
        hostid = host["hostid"]

        if not host["interfaces"]:
            continue

        ip = host["interfaces"][0]["ip"]

        if ip in ["127.0.0.1", "0.0.0.0", ""]:
            continue

        try:
            device = get_device(hostname)

            if not device:
                device = create_device(hostname, hostid)
                logging.info(f"DEVICE CREATED {hostname}")
                print(f"[OK] Device criado: {hostname}")

            device_id = device["id"]

            interface = get_interface(device_id)
            if not interface:
                interface = create_interface(device_id)
                logging.info(f"INTERFACE CREATED {hostname}")
                print(f"[OK] Interface criada: {hostname}")

            interface_id = interface["id"]

            ip_obj = get_ip(ip)
            if not ip_obj:
                ip_obj = create_ip(interface_id, ip)
                logging.info(f"IP CREATED {hostname} {ip}")
                print(f"[OK] IP criado: {ip}")
            else:
                update_ip(ip_obj["id"], interface_id)
                logging.info(f"IP UPDATED {hostname} {ip}")

            ip_id = ip_obj["id"]
            set_primary_ip(device_id, ip_id)
            logging.info(f"PRIMARY IP SET {hostname}")
            print(f"[OK] Sincronizado: {hostname} ({ip})")

        except Exception as e:
            logging.error(f"{hostname}: {str(e)}")
            print(f"[ERRO] {hostname}: {e}")


if __name__ == "__main__":
    main()

