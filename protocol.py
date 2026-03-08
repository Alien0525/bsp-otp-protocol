"""
3-Party One-Time Pad Protocol — Formal BSP State Machine Edition
SINGLE SOURCE OF TRUTH
State: S = (PL, JL, PML, PMR, JR, PR)
"""

def build_bsp_dict(n):
    """Pre-builds the static BSP tree map over [0, N+1]."""
    tree = {}
    from collections import deque
    queue = deque([(0, n + 1)])
    while queue:
        lo, hi = queue.popleft()
        if hi - lo < 2: continue
        mid = (lo + hi) // 2
        
        left_mid = (lo + mid) // 2 if (mid - lo) >= 2 else None
        right_mid = (mid + hi) // 2 if (hi - mid) >= 2 else None
        
        tree[mid] = {'pos': mid, 'left': left_mid, 'right': right_mid}
        
        queue.append((lo, mid))
        queue.append((mid, hi))
    return tree

def get_safe_node(tree, start_pos, gap_lo, gap_hi, d):
    """
    Recursively finds the next available safe descendant in the tree.
    Moves Left or Right depending on which boundary is encroaching.
    """
    curr = start_pos
    while curr is not None and curr in tree:
        if curr - gap_lo > d and gap_hi - curr > d:
            return curr
        elif curr - gap_lo <= d:
            curr = tree[curr]['right']
        else:
            curr = tree[curr]['left']
    return None

class ThreePartyProtocol:
    def __init__(self, n, d):
        self.n = n
        self.d = d
        self.parties = ['A', 'B', 'C']

        # Formal State Variables
        self.pl = 0
        self.pr = n + 1
        self.pml = n // 2
        self.pmr = n // 2
        
        self.tree = build_bsp_dict(n)
        root = (0 + n + 1) // 2
        
        self.jl = get_safe_node(self.tree, self.tree[root]['left'], self.pl, self.pml, self.d)
        self.jr = get_safe_node(self.tree, self.tree[root]['right'], self.pmr, self.pr, self.d)

        # Role mappings
        self.party_roles = {'A': 'L', 'C': 'M', 'B': 'R'}
        self.role_parties = {'L': 'A', 'M': 'C', 'R': 'B'}

        self.has_sent = {'A': False, 'B': False, 'C': False}
        self.used_pads = set()
        self.messages_sent = {'A': 0, 'B': 0, 'C': 0}
        self.jump_log = []

    # Properties for backward compatibility with testing.py
    @property
    def left_party(self): return self.role_parties['L']
    @property
    def middle_party(self): return self.role_parties['M']
    @property
    def right_party(self): return self.role_parties['R']
    @property
    def last_used(self):
        return {self.role_parties['L']: self.pl, self.role_parties['R']: self.pr, self.role_parties['M']: self.pml}
    @property
    def middle_left_boundary(self): return {self.role_parties['M']: self.pml}
    @property
    def middle_right_boundary(self): return {self.role_parties['M']: self.pmr}

    def get_next_pad(self, party):
        role = self.party_roles[party]
        if not self.has_sent[party]:
            if role == 'L': return self.pl + 1
            if role == 'R': return self.pr - 1
            if role == 'M': return self.pml

        if role == 'L': return self.pl + 1
        if role == 'R': return self.pr - 1
        if role == 'M':
            # Occupy the jump pad first before expanding
            if self.pml == self.pmr and self.pml not in self.used_pads:
                return self.pml
            
            left_gap = self.pml - self.pl - 1
            right_gap = self.pr - self.pmr - 1
            if left_gap > right_gap: return self.pml - 1
            else: return self.pmr + 1

    def can_send(self, party):
        pad = self.get_next_pad(party)
        role = self.party_roles[party]
        
        if pad in self.used_pads: return False
        if pad < 1 or pad > self.n: return False

        if role == 'L':
            if self.pml - pad <= self.d: return False
        elif role == 'R':
            if pad - self.pmr <= self.d: return False
        elif role == 'M':
            if pad - self.pl <= self.d: return False
            if self.pr - pad <= self.d: return False
        return True

    def check_and_swap(self):
        # Scenario 1: Left Segment Exhausted
        if self.pml - self.pl <= self.d + 1:
            if self.jr is not None:
                old_left = self.role_parties['L']
                old_mid = self.role_parties['M']

                # S -> S' Equations
                self.pl = self.pmr
                jump_pad = self.jr
                new_jl = get_safe_node(self.tree, self.tree[self.jr]['left'], self.pl, jump_pad, self.d)
                new_jr = get_safe_node(self.tree, self.tree[self.jr]['right'], jump_pad, self.pr, self.d)
                
                self.pml = jump_pad
                self.pmr = jump_pad
                self.jl = new_jl
                self.jr = new_jr

                self.jump_log.append({'jumped_party': old_left, 'new_role': 'middle', 'bsp_node': jump_pad, 'gap': (self.pl, self.pr)})
                
                self.party_roles[old_mid] = 'L'
                self.party_roles[old_left] = 'M'
                self.role_parties['L'] = old_mid
                self.role_parties['M'] = old_left

        # Scenario 2: Right Segment Exhausted
        elif self.pr - self.pmr <= self.d + 1:
            if self.jl is not None:
                old_right = self.role_parties['R']
                old_mid = self.role_parties['M']

                # S -> S' Equations
                self.pr = self.pml
                jump_pad = self.jl
                new_jr = get_safe_node(self.tree, self.tree[self.jl]['right'], jump_pad, self.pr, self.d)
                new_jl = get_safe_node(self.tree, self.tree[self.jl]['left'], self.pl, jump_pad, self.d)
                
                self.pml = jump_pad
                self.pmr = jump_pad
                self.jl = new_jl
                self.jr = new_jr

                self.jump_log.append({'jumped_party': old_right, 'new_role': 'middle', 'bsp_node': jump_pad, 'gap': (self.pl, self.pr)})
                
                self.party_roles[old_mid] = 'R'
                self.party_roles[old_right] = 'M'
                self.role_parties['R'] = old_mid
                self.role_parties['M'] = old_right

    def send_message(self, party):
        if not self.can_send(party): return None
        pad = self.get_next_pad(party)
        role = self.party_roles[party]

        # S -> S' Outward Expansion Updates
        if role == 'L':
            self.pl = pad
            if self.jl is not None and self.jl - self.pl <= self.d:
                self.jl = get_safe_node(self.tree, self.tree[self.jl]['right'], self.pl, self.pml, self.d)
        elif role == 'R':
            self.pr = pad
            if self.jr is not None and self.pr - self.jr <= self.d:
                self.jr = get_safe_node(self.tree, self.tree[self.jr]['left'], self.pmr, self.pr, self.d)
        elif role == 'M':
            if pad < self.pml or (self.pml == self.pmr and not self.has_sent[party]):
                self.pml = pad
                if self.jl is not None and self.pml - self.jl <= self.d:
                    self.jl = get_safe_node(self.tree, self.tree[self.jl]['left'], self.pl, self.pml, self.d)
            if pad > self.pmr or (self.pml == self.pmr and not self.has_sent[party]):
                self.pmr = pad
                if self.jr is not None and self.jr - self.pmr <= self.d:
                    self.jr = get_safe_node(self.tree, self.tree[self.jr]['right'], self.pmr, self.pr, self.d)

        self.has_sent[party] = True
        self.used_pads.add(pad)
        self.messages_sent[party] += 1
        
        self.check_and_swap()
        return pad

    def get_tree_for_ui(self):
        from collections import defaultdict, deque
        by_level = defaultdict(list)
        root = (0 + self.n + 1) // 2
        queue = deque([(root, 1)])
        
        def check_safety(pos):
            if pos == self.jl or pos == self.jr: return 'active'
            if self.pl < pos < self.pml and pos - self.pl > self.d and self.pml - pos > self.d: return 'safe'
            if self.pmr < pos < self.pr and pos - self.pmr > self.d and self.pr - pos > self.d: return 'safe'
            return 'unsafe'

        while queue:
            pos, level = queue.popleft()
            node = self.tree[pos]
            by_level[level].append({'pos': pos, 'status': check_safety(pos)})
            if node['left']: queue.append((node['left'], level + 1))
            if node['right']: queue.append((node['right'], level + 1))
            
        return {lvl: sorted(nodes, key=lambda x: x['pos']) for lvl, nodes in by_level.items()}

    def get_stats(self):
        """Returns the fully baked stats dictionary required by the Web UI and server."""
        # 1. Properly call the new UI tree builder method
        nodes_by_level = self.get_tree_for_ui()
        
        # 2. Extract the dynamic config string
        current_config = f"{self.left_party}-{self.middle_party}-{self.right_party}"
        
        return {
            'total': self.n,
            'used': len(self.used_pads),
            'wasted': self.n - len(self.used_pads),
            'efficiency': ((self.n - len(self.used_pads)) / self.n) * 100 if self.n > 0 else 0,
            'sent': self.messages_sent,
            'jumps': len(self.jump_log),
            
            # These populate the tree and the badges on the frontend
            'bsp_nodes_by_level': nodes_by_level,
            'config': current_config,
            
            # Formal Tuple State Variable Mapping
            'state_tuple': {
                "PL": self.pl, 
                "JL": self.jl, 
                "PML": self.pml, 
                "PMR": self.pmr, 
                "JR": self.jr, 
                "PR": self.pr
            }
        }