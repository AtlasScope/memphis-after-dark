// The Interstate bridges are part of the road channel, the two old rail bridges of the rail channel.
uniform float uRoadLens, uRailLens;
float belongsTo(int channel) { return channel == 1 ? uRoadLens : channel == 2 ? uRailLens : 0.0; }
