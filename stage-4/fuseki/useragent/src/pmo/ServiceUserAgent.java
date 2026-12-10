package pmo;

import org.apache.jena.http.sys.RegistryRequestModifier;
import org.apache.jena.sys.JenaSubsystemLifecycle;

/**
 * Gives Fuseki's outgoing SERVICE (federated query) calls a descriptive User-Agent.
 *
 * Wikidata's query service refuses requests that use a generic library name such as
 * "Java-http-client", which is what Jena sends by default. Jena runs this class
 * automatically at start-up (it is listed in META-INF/services), so no change to the
 * queries or to config.ttl is needed.
 */
public class ServiceUserAgent implements JenaSubsystemLifecycle {

    static final String USER_AGENT =
        "CMM304-PMO/1.0 (student coursework; https://github.com/KPSProjects/cmm304-pmo) Apache-Jena/4.10";

    @Override
    public void start() {
        for (String prefix : new String[] { "http://", "https://" }) {
            RegistryRequestModifier.get().addPrefix(prefix,
                (params, headers) -> headers.put("User-Agent", USER_AGENT));
        }
    }

    @Override
    public void stop() { }

    @Override
    public int level() { return 9000; }   // after Jena's own HTTP set-up
}
