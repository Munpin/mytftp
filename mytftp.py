#!/usr/bin/python3

import socket
import argparse
import sys
import os
from struct import pack

DEFAULT_PORT = 69
BLOCK_SIZE = 512
DEFAULT_TRANSFER_MODE = 'octet'
TIME_OUT = 1.0
MAX_TRY = 5

OPCODE = {'RRQ': 1, 'WRQ': 2, 'DATA': 3, 'ACK': 4, 'ERROR': 5}
MODE = {'netascii': 1, 'octet': 2, 'mail': 3}
ERROR_CODE = {
    0: "Not defined, see error message (if any).",
    1: "File not found.",
    2: "Access violation.",
    3: "Disk full or allocation exceeded.",
    4: "Illegal TFTP operation.",
    5: "Unknown transfer ID.",
    6: "File already exists.",
    7: "No such user."
}


def send_rrq(sock, filename, mode, server_address):
    fname = bytes(filename, 'utf-8')
    format = f'>h{len(fname)}sB{len(mode)}sB'
    rrq_message = pack(format, OPCODE['RRQ'], fname, 0, bytes(mode, 'utf-8'), 0)
    sock.sendto(rrq_message, server_address)
    print(f'=> RRQ message: {rrq_message}')
    return rrq_message


def send_wrq(sock, filename, mode, server_address):
    fname = bytes(filename, 'utf-8')
    format = f'>h{len(fname)}sB{len(mode)}sB'
    wrq_message = pack(format, OPCODE['WRQ'], fname, 0, bytes(mode, 'utf-8'), 0)
    sock.sendto(wrq_message, server_address)
    print(f'=> WRQ message: {wrq_message}')
    return wrq_message


def send_ack(sock, seq_num, server_address):
    ack_message = pack('>hH', OPCODE['ACK'], seq_num)
    sock.sendto(ack_message, server_address)
    print(f'=> Block number: {seq_num}, Ack message: {ack_message}')
    return ack_message


def send_data(sock, seq_num, data, server_address):
    data_message = pack('>hH', OPCODE['DATA'], seq_num) + data
    sock.sendto(data_message, server_address)
    print(f'=> Block number: {seq_num}, Data: {len(data)} bytes')
    return data_message


def receive_message(sock, last_message, server_address):
    retry = 0
    while True:
        try:
            return sock.recvfrom(BLOCK_SIZE + 4)
        except (socket.timeout, ConnectionResetError):
            retry += 1
            if retry <= MAX_TRY:
                print(f'timeout, retransmit previous message ({retry}/{MAX_TRY})')
                sock.sendto(last_message, server_address)
            else:
                return None, None


def print_error(message):
    error_code = int.from_bytes(message[2:4], 'big')
    error_msg = message[4:-1].decode('utf-8', errors='replace')
    print(f'Error: {ERROR_CODE.get(error_code, "Unknown error.")} ({error_msg})')


def do_download(sock, server_address, filename):

    last_message = send_rrq(sock, filename, DEFAULT_TRANSFER_MODE, server_address)

    file = open(filename, 'wb')
    expected_block_number = 1
    last_ack_number = 0
    success = False

    while True:
        message, address = receive_message(sock, last_message, server_address)

        if message is None:
            print(f'Error: No response from server after {MAX_TRY} tries.')
            break

        server_address = address
        opcode = int.from_bytes(message[:2], 'big')

        if opcode == OPCODE['DATA']:
            block_number = int.from_bytes(message[2:4], 'big')
            if block_number == expected_block_number:
                last_message = send_ack(sock, block_number, server_address)
                last_ack_number = block_number
                expected_block_number = block_number + 1
                file_block = message[4:]
                file.write(file_block)

                if len(file_block) < BLOCK_SIZE:
                    success = True
                    break
            else:
                last_message = send_ack(sock, last_ack_number, server_address)

        elif opcode == OPCODE['ERROR']:
            print_error(message)
            break

        else:
            print(f'Error: unexpected message type: {opcode}')
            break

    file.close()
    if success:
        print(f'Download complete: {filename}')
    else:
        os.remove(filename)
    return success


def do_upload(sock, server_address, filename):

    if not os.path.exists(filename):
        print(f'Error: {filename} does not exist.')
        return False

    last_message = send_wrq(sock, os.path.basename(filename),
                            DEFAULT_TRANSFER_MODE, server_address)

    file = open(filename, 'rb')
    block_number = 0
    file_block = b''
    success = False

    while True:
        message, address = receive_message(sock, last_message, server_address)

        if message is None:
            print(f'Error: No response from server after {MAX_TRY} tries.')
            break

        server_address = address
        opcode = int.from_bytes(message[:2], 'big')

        if opcode == OPCODE['ACK']:
            ack_number = int.from_bytes(message[2:4], 'big')
            if ack_number != block_number:
                continue

            if block_number > 0 and len(file_block) < BLOCK_SIZE:
                success = True
                break

            file_block = file.read(BLOCK_SIZE)
            block_number = block_number + 1
            last_message = send_data(sock, block_number, file_block, server_address)

        elif opcode == OPCODE['ERROR']:
            print_error(message)
            break

        else:
            print(f'Error: unexpected message type: {opcode}')
            break

    file.close()
    if success:
        print(f'Upload complete: {filename}')
    return success


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description='TFTP client program')
    parser.add_argument(dest="host", help="Server IP address or domain name", type=str)
    parser.add_argument(dest="operation", help="get or put a file", type=str)
    parser.add_argument(dest="filename", help="name of file to transfer", type=str)
    parser.add_argument("-p", "--port", dest="port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    try:
        server_ip = socket.gethostbyname(args.host)
    except socket.gaierror:
        print(f'Error: Unknown host {args.host}')
        sys.exit(1)

    server_address = (server_ip, args.port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(TIME_OUT)

    if args.operation == 'get':
        result = do_download(sock, server_address, args.filename)

    elif args.operation == 'put':
        result = do_upload(sock, server_address, args.filename)

    else:
        print('Error: operation must be get or put')
        result = False

    sock.close()
    sys.exit(0 if result else 1)
