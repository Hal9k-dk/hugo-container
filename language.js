function preferred(request) {
    var header = request.variables.http_accept_language || "";
    var candidates = [];
    var tokens = header.split(",");

    for (var i = 0; i < tokens.length; i++) {
        var parts = tokens[i].split(";");
        var range = parts[0].trim().toLowerCase();
        var match = /^(da|en)(?:-[a-z0-9]+)*$/.exec(range);
        if (!match) {
            continue;
        }

        var quality = 1;
        var sawQuality = false;
        var valid = true;
        for (var j = 1; j < parts.length; j++) {
            var part = parts[j].trim();
            var param = /^([^=]+)=(.*)$/.exec(part);
            if (!param) {
                if (/^q(?:\s|$)/i.test(part)) {
                    valid = false;
                    break;
                }
                continue;
            }
            if (param[1].trim().toLowerCase() !== "q") {
                continue;
            }
            if (sawQuality || !/^(?:0(?:\.\d{0,3})?|1(?:\.0{0,3})?)$/.test(param[2].trim())) {
                valid = false;
                break;
            }
            sawQuality = true;
            quality = Number(param[2].trim());
        }
        if (valid && quality > 0) {
            candidates.push({language: match[1], quality: quality, order: i});
        }
    }

    candidates.sort(function (a, b) {
        return b.quality - a.quality || a.order - b.order;
    });
    return candidates.length ? candidates[0].language : "da";
}

export default {preferred};
