// The offline skirmish host occupies slot 0. Free its starting position for a bot duel.
function eventGameInit()
{
    transformPlayerToSpectator(0);
}
