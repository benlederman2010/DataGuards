import json
import threading
import socket
from datetime import datetime

from Protocol import Protocol
from ProtocolMessage import ProtocolMessage
from ProtocolError import ProtocolError
from auth_service import register, login


class ClientHandler(threading.Thread):
    def __init__(self, client_socket, client_address, server):
        super().__init__()
        self.__sock = client_socket
        self.__address = client_address
        self.__server = server
        self.name = f"Client - {client_address[0]}:{client_address[1]}"
        self.__user_id = None

    def run(self):
        try:
            self.__serve()
        finally:
            self.__user_id = None
            try:
                self.__sock.close()
            except OSError:
                pass
            self.__server.remove_handler(self)
            print(f"[-] {self.name} disconnected.")

    def __serve(self):
        while True:
            try:
                msg = Protocol.receive(self.__sock)
                if not msg:
                    break

                print(f"Received from {self.__address}: {msg.command}")
                response = self.__process(msg)

                if not self.__reply(response) or response.command == "BYE":
                    break
            except ProtocolError as e:
                if not self.__reply(ProtocolMessage("ERROR", str(e))):
                    break
            except (socket.error, OSError):
                break

    def __parse_credentials(self, raw_data):
        try:
            data = json.loads(raw_data)
        except json.JSONDecodeError:
            return None, None

        if not isinstance(data, dict):
            return None, None

        username = data.get("username")
        password = data.get("password")

        if not isinstance(username, str) or not isinstance(password, str):
            return None, None

        return username, password

    def __process(self, msg):
        command = msg.command
        if command == "PING":
            return ProtocolMessage("PING", "PONG")
        elif command == "ECHO":
            return ProtocolMessage("ECHO", msg.data)
        elif command == "TIME":
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return ProtocolMessage("TIME", current_time)
        elif command == "EXIT":
            return ProtocolMessage("BYE", "Connection closed")
        elif command == "CLIENTS":
            return ProtocolMessage("CLIENTS", str(self.__server.client_count()))
        elif command == "REGISTER":
            username, password = self.__parse_credentials(msg.data)
            if username is None:
                return ProtocolMessage("ERROR", "INVALID_REQUEST")

            ok, result = register(username, password)
            if ok:
                return ProtocolMessage("REGISTER", "OK")
            return ProtocolMessage("ERROR", result)
        elif command == "LOGIN":
            if self.__user_id is not None:
                return ProtocolMessage("ERROR", "INVALID_REQUEST")

            username, password = self.__parse_credentials(msg.data)
            if username is None:
                return ProtocolMessage("ERROR", "INVALID_REQUEST")

            ok, result = login(username, password)
            if ok:
                self.__user_id = result
                return ProtocolMessage("LOGIN", "OK")
            return ProtocolMessage("ERROR", result)
        elif command == "LOGOUT":
            if self.__user_id is None:
                return ProtocolMessage("ERROR", "NOT_AUTHENTICATED")
            self.__user_id = None
            return ProtocolMessage("LOGOUT", "OK")
        else:
            return ProtocolMessage("ERROR", f"Unknown command '{command}'")

    def __reply(self, message):
        try:
            Protocol.send(self.__sock, message)
            return True
        except Exception:
            return False

    def stop(self):
        try:
            self.__sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass