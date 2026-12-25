import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

def solve(data):
    players_data = {p['name']: p for p in data['players']}
    periods = data['periods']
    min_games = data['min_games']
    pair_limit = data['pair_limit']
    new_until = data['new_until']
    top = data['top']
    grace = data['grace']
    decay = data['decay']
    floor = data['floor']
    
    # Initialize player state
    players = {}
    for p in data['players']:
        players[p['name']] = {
            'rating': p['rating'],
            'peak': p['peak'],
            'games': p['games'],
            'collected': []  # For unrated players
        }
    
    # Track last participation for grace period
    last_participation = {p['name']: -1 for p in data['players']}
    
    # Process each period
    for period_idx, period in enumerate(periods):
        # Collect rated games per player pair
        pair_games = defaultdict(list)
        participation = set()
        
        for game in period:
            a, b = game['a'], game['b']
            winner = game['winner']
            forfeit = game['forfeit']
            
            # Track participation
            if forfeit:
                participation.add(winner)
            else:
                participation.add(a)
                participation.add(b)
            
            # Forfeited games don't get rated
            if forfeit:
                continue
            
            # Both players must have ratings to be rated (unless collecting for new player)
            pair_key = tuple(sorted([a, b]))
            pair_games[pair_key].append({'a': a, 'b': b, 'winner': winner})
        
        # Only keep first pair_limit games per pair
        rated_games = []
        for pair_key, games_list in pair_games.items():
            rated_games.extend(games_list[:pair_limit])
        
        # Separate games: those where both have ratings vs those where at least one doesn't
        games_with_ratings = []
        games_without_ratings = []
        
        for game in rated_games:
            a, b = game['a'], game['b']
            if players[a]['rating'] is not None and players[b]['rating'] is not None:
                games_with_ratings.append(game)
            elif players[a]['rating'] is not None or players[b]['rating'] is not None:
                games_without_ratings.append(game)
        
        # Calculate rating changes for players with ratings
        player_scores = defaultdict(lambda: {'sum_diff': 0, 'count': 0})
        
        for game in games_with_ratings:
            a, b = game['a'], game['b']
            winner = game['winner']
            
            # Score for a
            if winner == a:
                score_a = 1000
            elif winner == b:
                score_a = 0
            else:
                score_a = 500
            
            # Expected score for a
            rating_diff = players[a]['rating'] - players[b]['rating']
            rating_diff = max(-400, min(400, rating_diff))
            expected_a = 500 + rating_diff
            
            player_scores[a]['sum_diff'] += score_a - expected_a
            player_scores[a]['count'] += 1
            
            # Score for b
            score_b = 1000 - score_a
            expected_b = 500 - rating_diff
            
            player_scores[b]['sum_diff'] += score_b - expected_b
            player_scores[b]['count'] += 1
        
        # Collect games for players without rating
        for game in games_without_ratings:
            a, b = game['a'], game['b']
            winner = game['winner']
            
            if players[a]['rating'] is None:
                opp_rating = players[b]['rating']
                if winner == a:
                    value = opp_rating + 400
                elif winner == b:
                    value = opp_rating - 400
                else:
                    value = opp_rating
                players[a]['collected'].append(value)
            
            if players[b]['rating'] is None:
                opp_rating = players[a]['rating']
                if winner == b:
                    value = opp_rating + 400
                elif winner == a:
                    value = opp_rating - 400
                else:
                    value = opp_rating
                players[b]['collected'].append(value)
        
        # Update ratings for players with ratings
        for pname in players:
            if players[pname]['rating'] is None:
                continue
            
            # Apply decay for inactivity
            if pname not in participation:
                periods_inactive = period_idx - last_participation[pname]
                if periods_inactive > grace:
                    for _ in range(min(periods_inactive - grace, 1)):
                        players[pname]['rating'] = max(players[pname]['rating'] - decay, floor)
            else:
                last_participation[pname] = period_idx
            
            # Apply rating change from games
            if pname in player_scores:
                is_top = players[pname]['peak'] >= top
                is_new = players[pname]['games'] < new_until
                
                if is_top:
                    factor = 10
                elif is_new:
                    factor = 40
                else:
                    factor = 20
                
                sum_diff = player_scores[pname]['sum_diff']
                change = Decimal(sum_diff) * Decimal(factor) / Decimal(1000)
                change = int(change.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                
                players[pname]['rating'] += change
                players[pname]['games'] += player_scores[pname]['count']
                
                # Update peak
                if players[pname]['rating'] > players[pname]['peak']:
                    players[pname]['peak'] = players[pname]['rating']
        
        # Assign rating to players who reached min_games
        for pname in players:
            if players[pname]['rating'] is None and len(players[pname]['collected']) >= min_games:
                avg_rating = sum(players[pname]['collected']) // len(players[pname]['collected'])
                players[pname]['rating'] = avg_rating
                players[pname]['peak'] = avg_rating
                players[pname]['games'] = len(players[pname]['collected'])
                players[pname]['collected'] = []
                last_participation[pname] = period_idx
    
    # Format output
    rated = []
    unrated = []
    
    for pname in players:
        p = players[pname]
        if p['rating'] is not None:
            rated.append({
                'name': pname,
                'rating': p['rating'],
                'peak': p['peak'],
                'games': p['games']
            })
        else:
            unrated.append({
                'name': pname,
                'rating': None,
                'peak': None,
                'games': len(p['collected'])
            })
    
    # Sort rated: by rating desc, then by games asc, then by name asc
    rated.sort(key=lambda x: (-x['rating'], x['games'], x['name']))
    
    # Sort unrated: by name asc
    unrated.sort(key=lambda x: x['name'])
    
    return rated + unrated
