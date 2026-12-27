"""The program for the graphics chip, scoped to ChipPopulation."""

KERNEL: str = """
// One network hears one scene. All neurons of a layer change at the same moment, as in the app.
__kernel void hear(
    __global const float *sound, __global const char *group, __global const int *network,
    __global const int *watched, __global const float *bias, __global const float *leak,
    __global const int *layer, __global const int *first, __global const int *source,
    __global const float *weight, __global int *found,
    const int hops, const int inputs, const int burn)
{
    const int one = get_global_id(0), scene = get_global_id(1);
    const int start = network[one], count = network[one + 1] - start;
    float state[MOST], fresh[MOST];
    int seen[UNITS * GROUPS];
    for (int i = 0; i < count; i++) state[i] = 0.0f;
    for (int i = 0; i < UNITS * GROUPS; i++) seen[i] = 0;
    for (int hop = 0; hop < hops; hop++) {
        __global const float *now = sound + (scene * hops + hop) * inputs;
        int begin = 0;
        while (begin < count) {
            const int depth = layer[start + begin];
            int end = begin;
            for (; end < count && layer[start + end] == depth; end++) {
                const int node = start + end;
                float sum = bias[node];
                for (int k = first[node]; k < first[node + 1]; k++)
                    sum += weight[k] * (source[k] < inputs ? now[source[k]]
                                                           : state[source[k] - inputs]);
                fresh[end] = state[end] + leak[node] * (tanh(sum) - state[end]);
            }
            for (int i = begin; i < end; i++) state[i] = fresh[i];
            begin = end;
        }
        const int kind = group[scene * hops + hop];
        if (hop < burn || kind < 0) continue;
        for (int unit = 0; unit < UNITS; unit++) {
            const int at = watched[one * UNITS + unit];
            if (at >= 0 && state[at] > 0.0f) seen[unit * GROUPS + kind]++;
        }
    }
    __global int *mine = found + (one * get_global_size(1) + scene) * UNITS * GROUPS;
    for (int i = 0; i < UNITS * GROUPS; i++) mine[i] = seen[i];
}
"""
