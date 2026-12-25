#include <stdlib.h>

struct history {
    size_t size;
    size_t count;
    double *values;
};

struct history *history_new(size_t size) {
    if (size == 0) return NULL;

    struct history *h = malloc(sizeof(struct history));
    h->size = size;
    h->count = 0;
    h->values = malloc(size * sizeof(double));
    return h;
}

void history_add(struct history *h, double value) {
    h->values[h->count % h->size] = value;
    h->count += 1;
}

double history_mean(const struct history *h) {
    size_t used = h->count < h->size ? h->count : h->size;
    double sum = 0;
    for (size_t i = 0; i < used; i++) sum += h->values[i];
    return sum / used;
}

void history_free(struct history *h) {
    free(h->values);
    free(h);
}

size_t history_values(const struct history *h, double *out, size_t max) {
    size_t used = h->count < h->size ? h->count : h->size;
    size_t first = h->count - used;
    if (used > max) used = max;
    for (size_t i = 0; i < used; i++) out[i] = h->values[(first + i) % h->size];
    return used;
}
