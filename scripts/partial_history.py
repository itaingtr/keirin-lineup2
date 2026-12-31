"""New-card readers retain verified history beside explicit unresolved riders.

Archived assets remain unchanged. Unresolved registrations can carry only empty
history, never a shared-file reference or a rating identity.
"""
def reader_asset(name, content, day):
    if day < '20270101' or not name.endswith('.js'):
        return name, content
    script=content.decode()
    if name.startswith('previous-meetings'):
        old="/^\\d{6}$/.test(player.player_id || '') && player.player_id === card.playerId"
        new="(/^\\d{6}$/.test(player.player_id || '') && player.player_id === card.playerId || target >= '2027-01-01' && card.identityPending === true && !card.playerId && player.identity_pending === true && player.player_id === null && player.meetings?.length === 0)"
    elif name.startswith('ten-meetings'):
        old="/^\\d{6}$/.test(player.player_id || '')\n          && player.player_id === person.playerId"
        new="(/^\\d{6}$/.test(player.player_id || '') && player.player_id === person.playerId || target >= '2027-01-01' && person.identityPending === true && !person.playerId && player.identity_pending === true && player.player_id === null && player.meetings?.length === 0 && !player.history_ref)"
        script=script.replace("const ref=player.history_ref;", "if(player.identity_pending === true && player.player_id === null){require(player.meetings?.length === 0 && !player.history_ref,'pending history must be empty');continue;}\n      const ref=player.history_ref;",1)
        # Inside the asynchronous selected-race loader, return from the callback.
        script=script.replace("const ref=player.history_ref;\n        if(!fileLoads", "if(player.identity_pending === true && player.player_id === null)return;\n        const ref=player.history_ref;\n        if(!fileLoads",1)
        script=script.replace("?.history_ref.path!==p.history_ref.path", "?.history_ref?.path!==p.history_ref?.path")
    else:
        return name, content
    if old not in script:
        raise ValueError('Partial-history reader validation anchor missing: '+name)
    script=script.replace(old,new,1)
    script=script.replace("+ player.playerId;", "+ (player.playerId || 'car-'+number);")
    script=script.replace("+'-'+player.playerId;", "+'-'+(player.playerId || 'car-'+number);")
    return name.replace('.js','-partial.js'),script.encode()
