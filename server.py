"""
Simple HTTP Server to bridge the Web UI with protocol.py
"""
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import random
from protocol import ThreePartyProtocol

active_protocol = None
blocked_counts = {'A': 0, 'B': 0, 'C': 0}

class ProtocolHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.path = 'index.html'
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        global active_protocol, blocked_counts
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        data = json.loads(post_data.decode('utf-8'))
        
        response = {}
        
        if self.path == '/init':
            n = int(data.get('n', 100))
            d = int(data.get('d', 5))
            active_protocol = ThreePartyProtocol(n, d)
            blocked_counts = {'A': 0, 'B': 0, 'C': 0}
            stats = active_protocol.get_stats()
            response = {
                'status': 'ok',
                'msg': 'Protocol Initialized',
                'bsp_nodes_by_level': stats['bsp_nodes_by_level'],
                'state_tuple': stats['state_tuple']
            }
            
        elif self.path == '/run':
            batch_size = int(data.get('batch_size', 1))
            party_probs = data.get('probs', {'A': 0.33, 'B': 0.33, 'C': 0.34})
            
            trace = []
            protocol_blocked = False
            blocked_party_trigger = None
            
            for _ in range(batch_size):
                rand = random.random()
                if rand < party_probs['A']: party = 'A'
                elif rand < party_probs['A'] + party_probs['B']: party = 'B'
                else: party = 'C'

                prev_jumps = len(active_protocol.jump_log)
                pad = active_protocol.send_message(party)
                stats = active_protocol.get_stats()
                
                step_data = {
                    'party': party,
                    'pad': pad,
                    'is_bsp_jump': False,
                    'state_tuple': stats['state_tuple'],
                    'bsp_nodes_by_level': stats['bsp_nodes_by_level']
                }

                if pad is not None:
                    if len(active_protocol.jump_log) > prev_jumps:
                        latest_jump = active_protocol.jump_log[-1]
                        step_data['is_bsp_jump'] = True
                        step_data['bsp_node']    = latest_jump['bsp_node']
                else:
                    protocol_blocked = True
                    blocked_party_trigger = party
                    blocked_counts[party] += 1

                trace.append(step_data)

            response = {
                'trace': trace,
                'stats': active_protocol.get_stats(),
                'blocked': protocol_blocked,
                'blocked_party': blocked_party_trigger,
                'blocked_counts': blocked_counts,
            }

        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode('utf-8'))

if __name__ == '__main__':
    print("Starting server on http://localhost:8000...")
    HTTPServer(('localhost', 8000), ProtocolHandler).serve_forever()